"""Non-speech sound tagger (9 Dec): crying, screaming, sigh, cough, sneeze, throat clearing, ...

Model: EfficientAT mn10_as (MobileNetV3 trained on AudioSet, 527 sound classes, mAP 0.471; MIT licence,
Schmid et al. 2023, github.com/fschmid56/EfficientAT, commit a425fdc). Weights and code live in
models/efficientat_mn10/ (git-ignored). It runs NEXT TO our emotion model on the same 3 s window; it does not
change the emotion model.

Two small pieces of its code needed torchvision / torchaudio, which this project does not install, so they are
re-written here with the same maths: ConvNormActivation (a conv + norm + activation block) and the Kaldi mel
filterbank. load_state_dict(strict=True) checks every weight matches the architecture.
"""
import contextlib
import io
import os
import sys
import types
from pathlib import Path

import numpy as np
import torch
from scipy.signal import resample_poly
from torch import nn

ROOT = Path(__file__).resolve().parent.parent
TAGGER_DIR = ROOT / "models" / "efficientat_mn10"
WEIGHTS = TAGGER_DIR / "mn10_as_mAP_471.pt"
SR_IN, SR_TAGGER = 16000, 32000
PAD_TO_S = 10   # the model was trained on 10 s AudioSet clips; a bare 3 s window gives junk (measured 9 Dec:
                # a laugh read as "sawing 1.0"), the same window padded with silence to 10 s reads "snicker"

# AudioSet class index for each sound we care about (metadata/class_labels_indices.csv)
SOUNDS = {"speech": [0], "crying": [22], "baby_cry": [23], "whimper": [24], "wail_moan": [25], "sigh": [26],
          "screaming": [14], "shout": [8], "yell": [11], "laughter": [16, 18, 19, 20, 21], "crying_broad": [22, 24, 25], "breathing": [41],
          "gasp": [44], "cough": [47], "throat_clearing": [48], "sneeze": [49], "sniff": [50]}

# Display cut-offs, 9 Dec: the score at which <= 1% of 300 calm validation speech clips fire
# (results/nonspeech_check.json). Picked and scored on the same clips, clean audio: display only.
SHOW_CUTS = {"crying": 0.001, "screaming": 0.003, "sigh": 0.037, "cough": 0.001, "throat_clearing": 0.017, "sneeze": 0.01, "laughter": 0.012, "sniff": 0.0, "breathing": 0.007}


class _ConvNormActivation(nn.Sequential):
    """Same layer layout as torchvision.ops.misc.ConvNormActivation (so weight names match)."""

    def __init__(self, in_channels, out_channels, kernel_size=3, stride=1, padding=None, groups=1,
                 norm_layer=nn.BatchNorm2d, activation_layer=nn.ReLU, dilation=1, inplace=True, bias=None,
                 conv_layer=nn.Conv2d):
        if padding is None:
            padding = (kernel_size - 1) // 2 * dilation
        if bias is None:
            bias = norm_layer is None
        layers = [conv_layer(in_channels, out_channels, kernel_size, stride, padding, dilation=dilation,
                             groups=groups, bias=bias)]
        if norm_layer is not None:
            layers.append(norm_layer(out_channels))
        if activation_layer is not None:
            layers.append(activation_layer(**({} if inplace is None else {"inplace": inplace})))
        super().__init__(*layers)
        self.out_channels = out_channels


def _kaldi_mel_banks(n_mels, n_fft, sr, fmin, fmax):
    """Kaldi-style triangular mel filters (as torchaudio.compliance.kaldi.get_mel_banks, no VTLN warp)."""
    mel = lambda f: 1127.0 * np.log(1.0 + np.asarray(f, float) / 700.0)  # noqa: E731
    n_bins = n_fft // 2
    lo, hi = mel(fmin), mel(fmax if fmax > 0 else sr / 2 + fmax)
    delta = (hi - lo) / (n_mels + 1)
    b = np.arange(n_mels)[:, None]
    left, center, right = lo + b * delta, lo + (b + 1) * delta, lo + (b + 2) * delta
    m = mel(sr / n_fft * np.arange(n_bins))[None, :]
    up, down = (m - left) / (center - left), (right - m) / (right - center)
    banks = np.maximum(0.0, np.minimum(up, down))
    return torch.tensor(np.pad(banks, ((0, 0), (0, 1))), dtype=torch.float32)   # (n_mels, n_fft/2 + 1)


class _Mel(nn.Module):
    """EfficientAT's AugmentMelSTFT in eval mode (no augmentation): 32 kHz, 128 mels, 25 ms / 10 ms."""

    def __init__(self, n_mels=128, sr=SR_TAGGER, win_length=800, hopsize=320, n_fft=1024):
        super().__init__()
        self.n_fft, self.win, self.hop = n_fft, win_length, hopsize
        self.register_buffer("window", torch.hann_window(win_length, periodic=False), persistent=False)
        self.register_buffer("pre", torch.as_tensor([[[-.97, 1]]]), persistent=False)
        fmax = sr // 2 - 2000 // 2       # EfficientAT default: fmax = sr/2 - fmax_aug_range/2
        self.register_buffer("banks", _kaldi_mel_banks(n_mels, n_fft, sr, 0.0, fmax), persistent=False)

    def forward(self, x):
        x = nn.functional.conv1d(x.unsqueeze(1), self.pre).squeeze(1)
        x = torch.stft(x, self.n_fft, hop_length=self.hop, win_length=self.win, center=True,
                       normalized=False, window=self.window, return_complex=True).abs() ** 2
        x = (torch.matmul(self.banks, x) + 0.00001).log()
        return (x + 4.5) / 5.


def _load_model():
    code = str(TAGGER_DIR / "code")
    tv = types.ModuleType("torchvision")
    tv.ops = types.ModuleType("torchvision.ops")
    tv.ops.misc = types.ModuleType("torchvision.ops.misc")
    tv.ops.misc.ConvNormActivation = _ConvNormActivation
    saved = {k: sys.modules.get(k) for k in ("torchvision", "torchvision.ops", "torchvision.ops.misc", "models",
                                             "helpers")}
    sys.modules.update({"torchvision": tv, "torchvision.ops": tv.ops, "torchvision.ops.misc": tv.ops.misc})
    sys.modules.pop("models", None)
    sys.modules.pop("helpers", None)
    sys.path.insert(0, code)
    cwd = os.getcwd()
    try:
        os.chdir(code)                     # its helpers/utils.py reads metadata/ by a relative path
        from models.mn.model import get_model
        with contextlib.redirect_stdout(io.StringIO()):     # get_model prints the whole network
            model = get_model(width_mult=1.0, pretrained_name=None, strides=(2, 2, 2, 2), head_type="mlp")
    finally:
        os.chdir(cwd)
        sys.path.remove(code)
        for k in [k for k in sys.modules if k == "models" or k.startswith(("models.", "helpers"))]:
            del sys.modules[k]
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    model.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True), strict=True)
    return model.eval()


class SoundTagger:
    def __init__(self, device=None):
        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.model = _load_model().to(self.device)
        self.mel = _Mel().to(self.device).eval()

    @torch.no_grad()
    def all_scores(self, wav16k):
        """527 AudioSet probabilities (0..1, independent) for one 16 kHz mono clip."""
        w = np.asarray(wav16k, np.float32)
        if len(w) < PAD_TO_S * SR_IN:
            w = np.pad(w, (0, PAD_TO_S * SR_IN - len(w)))
        x = resample_poly(w, 2, 1).astype(np.float32)
        x = torch.from_numpy(x)[None].to(self.device)
        logits, _ = self.model(self.mel(x).unsqueeze(0))
        return torch.sigmoid(logits.float()).squeeze(0).cpu().numpy()

    def scores(self, wav16k):
        """{sound: probability} for the sounds in SOUNDS (max over a sound's AudioSet classes)."""
        s = self.all_scores(wav16k)
        self.last_all = s           # all 527, for the crying add-on (lucent/cry_addon.py) on the same window
        return {k: float(s[idx].max()) for k, idx in SOUNDS.items()}

    def heard(self, scores):
        """Sounds above their display cut-off, strongest first (score / cut-off)."""
        h = [(k, scores[k] / c) for k, c in SHOW_CUTS.items() if c > 0 and scores[k] > c]
        return [k for k, _ in sorted(h, key=lambda x: -x[1])]
