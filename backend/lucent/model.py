"""The emotion model: the last 3 s of a voice -> P(calm, angry, distressed), arousal and valence.

    audio -> telephone line -> emotion2vec+ large (3 layers) -> our GRU, memory carried across the call

Only what a live call needs. The training code is at commit 4b29ad2 (backend/scripts/).
"""
import json
import sys
import time
import types
from math import gcd
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from scipy.signal import butter, resample_poly, sosfilt
from torch import nn

SR = 16000
PHONE_SR = 8000
POOL = 5                # 5 x 20 ms frames = one 0.1 s step
MODEL_STATES = ("calm", "angry", "distressed")
MODELS = Path(__file__).resolve().parent.parent / "models"
GRU_DIR = MODELS / "calls_e2v_s42"
GRU_M = 0.7             # distressed scaling. 0.4 was picked on validation; raised 13 Dec after trying it by voice, not re-measured
BAND = butter(4, [300, 3400], btype="bandpass", fs=PHONE_SR, output="sos")


# ---- the telephone line, as in training ----

def resample(x, sr_from, sr_to):
    g = gcd(sr_from, sr_to)
    return resample_poly(x, sr_to // g, sr_from // g).astype(np.float32)


def mulaw(x, mu=255):
    """G.711 mu-law: compress, quantise to 8 bits, expand."""
    x = np.clip(x, -1, 1)
    y = np.sign(x) * np.log1p(mu * np.abs(x)) / np.log1p(mu)
    y = np.round((y + 1) / 2 * mu) / mu * 2 - 1
    return np.sign(y) * ((1 + mu) ** np.abs(y) - 1) / mu


def phone_line(x):
    """16 kHz in, 16 kHz out: 300-3400 Hz at 8 kHz, levelled, coded as a landline does."""
    y = sosfilt(BAND, resample(x, SR, PHONE_SR)).astype(np.float32)
    y = y / (np.max(np.abs(y)) + 1e-9) * 0.9
    return resample(mulaw(y).astype(np.float32), PHONE_SR, SR)


# ---- shapes for the Dev page ----

def rounded(x, digits=3):
    """Tensor or array -> nested lists of short floats."""
    x = x.detach().float().cpu().numpy() if torch.is_tensor(x) else np.asarray(x, np.float32)
    return np.round(x.astype(np.float64), digits).tolist()


def binned(feats, bins=32):
    """(steps, layers, dim) -> (steps, layers, bins): neighbouring features averaged, to draw as a heat map."""
    return rounded(feats.float().reshape(feats.shape[0], feats.shape[1], bins, -1).mean(-1))


def pool_newest(h, n_new):
    """Frames (n, 3, dim) at 50 per s -> 0.1 s steps (steps, 3, dim) for the newest n_new samples."""
    k = min(n_new // (SR // 50), len(h)) // POOL * POOL    # newest frames, whole steps only
    h = h[-k:]
    return h.reshape(k // POOL, POOL, h.shape[1], -1).mean(1)


# ---- the networks ----

def load_emotion2vec(size, device):
    """FunASR imports librosa, which we do not need and do not install: it gets an empty one. Transformers
    must be loaded before that."""
    from transformers import WhisperModel  # noqa: F401
    sys.modules.setdefault("librosa", types.ModuleType("librosa"))
    from funasr import AutoModel
    return AutoModel(model=f"emotion2vec/emotion2vec_plus_{size}", hub="hf", disable_update=True, device=device)


class Encoder:
    """emotion2vec+ large as numbers: three of its layers, 50 frames a second."""
    BLOCKS = (3, 5)     # outputs of blocks 4 and 6 of 8, plus the final one

    def __init__(self, device):
        self.net, self.device = load_emotion2vec("large", device).model.eval(), device
        self.extra = self.net.modality_encoders["AUDIO"].modality_cfg.num_extra_tokens
        self.grab = {}
        for b in self.BLOCKS:
            self.net.blocks[b].register_forward_hook(lambda mod, i, o, b=b: self.grab.__setitem__(b, o[0]))

    @torch.no_grad()
    def frames(self, x):
        """16 kHz audio -> (frames, 3, 1024)."""
        s = torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to(self.device)
        s = F.layer_norm(s, s.shape).view(1, -1)
        last = self.net.extract_features(s, padding_mask=None)["x"][0]
        return torch.stack([self.grab[b][0, self.extra:] for b in self.BLOCKS] + [last], 1)


class CallGRU(nn.Module):
    """Our model. Layer names match the saved weights."""

    def __init__(self, dim=1024, hid=128):
        super().__init__()
        self.lw = nn.Parameter(torch.zeros(3))                  # how much each encoder layer counts
        self.inp = nn.Sequential(nn.LayerNorm(dim), nn.Dropout(0.3), nn.Linear(dim, hid), nn.GELU())
        self.rnn = nn.GRU(hid, hid, 2, batch_first=True, dropout=0.3)
        self.state = nn.Linear(hid, len(MODEL_STATES))
        self.av = nn.Linear(hid, 2)


# ---- detectors: loaded once, shared by every call ----

class Detector:
    """What a call needs from an engine: `infer`, and m, the distressed scaling factor."""

    probe = None        # a dict while the Dev page is looking: infer() fills it with what it computed

    def infer(self, window, n_new, hidden):
        """One update -> P(calm, angry, distressed), (arousal, valence) in -1..+1 or None, new memory."""
        raise NotImplementedError

    def scaled(self, p):
        q = np.asarray(p) * np.array([1.0, 1.0, self.m])
        return q / q.sum()

    def reading(self, p):
        q = self.scaled(p)
        k = int(q.argmax())
        return {"state": MODEL_STATES[k], "confidence": float(q[k]), "audio_ok": True}


class GruDetector(Detector):
    """emotion2vec+ large and our GRU."""

    def __init__(self, device, model_dir=GRU_DIR):
        config = json.loads((model_dir / "config.json").read_text())
        if config["feats"] != "e2v_large" or config["cell"] != "gru" or config["norm_k"]:
            raise ValueError(f"{model_dir} is not a GRU on emotion2vec+ large")
        self.gru = CallGRU().to(device).eval()
        self.gru.load_state_dict(torch.load(model_dir / "best.pt", map_location=device))
        self.fx, self.dev, self.m = Encoder(device), device, GRU_M
        self.encoder, self.name = "emotion2vec+ large", f"emotion2vec+ and our GRU ({model_dir.name})"

    @torch.no_grad()
    def infer(self, window, n_new, hidden):
        t0 = time.perf_counter()
        feats = pool_newest(self.fx.frames(window), n_new)
        t1 = time.perf_counter()
        g = self.gru
        mix = torch.softmax(g.lw, 0)
        z = g.inp((feats[None].float() * mix[None, None, :, None]).sum(2))
        h, hidden = g.rnn(z, hidden)
        logits = g.state(h[0, -1])
        p = torch.softmax(logits, 0).cpu().numpy()
        av = torch.sigmoid(g.av(h[0, -1])).cpu().numpy() * 2 - 1
        if self.probe is not None:
            self.probe.update(
                features=binned(feats), feature_dim=feats.shape[-1], layer_weights=rounded(mix),
                projection=rounded(z[0]), memory=rounded(hidden[:, 0]), logits=rounded(logits),
                ms={"encoder": round(1000 * (t1 - t0)), "network": round(1000 * (time.perf_counter() - t1))})
        return p, av, hidden


class PlainDetector(Detector):
    """emotion2vec+ base as downloaded, for when our weights are missing. No memory, arousal or valence,
    so the stressed and resigned rules stay off. Its nine labels are grouped into our three."""
    GROUPS = {"calm": ("neutral", "happy"), "angry": ("angry", "disgusted"), "distressed": ("sad", "fearful")}

    def __init__(self, device):
        self.model, self.dev, self.m = load_emotion2vec("base", device), device, 1.0
        self.encoder = self.name = "emotion2vec+ base"

    def infer(self, window, n_new, hidden):
        t0 = time.perf_counter()
        r = self.model.generate(np.ascontiguousarray(window, dtype=np.float32), granularity="utterance",
                                disable_pbar=True)[0]
        labels = {name.split("/")[-1]: float(score) for name, score in zip(r["labels"], r["scores"])}
        p = np.array([sum(labels.get(k, 0.0) for k in self.GROUPS[s]) for s in MODEL_STATES])
        if self.probe is not None:
            self.probe.update(labels={k: round(v, 3) for k, v in labels.items()},
                              ms={"encoder": round(1000 * (time.perf_counter() - t0))})
        return p / max(p.sum(), 1e-9), None, None


ENGINES = {"e2v-gru": GruDetector, "e2v-base": PlainDetector}


def make_detector(engine="e2v-gru", device=None):
    return ENGINES[engine](device or ("cuda" if torch.cuda.is_available() else "cpu"))
