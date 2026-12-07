"""Step 3: turn every clip into numbers once, on the GPU.

1) WavLM (microsoft/wavlm-base-plus) on every clean speech clip AND every phone copy.
   Saved: data/feats/wavlm/<copy>/<original path>.npy, float16, shape (steps, 3, 768):
   one step per 0.1 s (the 20 ms frames averaged in fives), layers 4, 8 and 12 (of 12).
   <copy> is "clean" for the original, else the phone copy name (train1, amrnb_20, ...).
2) audEERING (wav2vec2-large-robust-12-ft-emotion-msp-dim) on every CLEAN speech clip:
   arousal, dominance, valence (0..1) -> data/feats/audeering.csv.
   These are the second answer key (see docs/HOW_IT_WORKS.md section 10), scored on clean audio,
   and used for the clean clip and all its phone copies. AI scores, not human ratings.

Empty audio files (19 OMG clips) are skipped and listed. Already-made files are skipped, so it
is safe to stop and rerun.
    python -I scripts/extract_features.py --limit 20   # trial
    python -I scripts/extract_features.py              # everything
"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
from phone_sim import DATA, _load  # noqa: E402
from transformers import WavLMModel  # noqa: E402
from transformers.models.wav2vec2.modeling_wav2vec2 import Wav2Vec2Model, Wav2Vec2PreTrainedModel  # noqa: E402

SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan"}
LAYERS = (4, 8, 12)
POOL = 5            # 5 x 20 ms = 0.1 s per step
CHUNK = 20 * 16000  # run long clips in 20 s pieces (GPU memory)
OUT = DATA / "feats"
WAVLM = "microsoft/wavlm-base-plus"
AUD = "audeering/wav2vec2-large-robust-12-ft-emotion-msp-dim"


class RegressionHead(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.dense = nn.Linear(c.hidden_size, c.hidden_size)
        self.dropout = nn.Dropout(c.final_dropout)
        self.out_proj = nn.Linear(c.hidden_size, c.num_labels)

    def forward(self, x):
        return self.out_proj(self.dropout(torch.tanh(self.dense(self.dropout(x)))))


class EmotionModel(Wav2Vec2PreTrainedModel):
    """audEERING's model class, as given on its model card."""
    def __init__(self, c):
        super().__init__(c)
        self.wav2vec2 = Wav2Vec2Model(c)
        self.classifier = RegressionHead(c)
        self.init_weights()

    def forward(self, x):
        return self.classifier(self.wav2vec2(x)[0].mean(dim=1))


def norm(x):
    """Zero mean, unit variance: audEERING's feature extractor does this (do_normalize=True).
    WavLM base-plus does NOT (do_normalize=False), so it gets the raw waveform."""
    return (x - x.mean()) / np.sqrt(x.var() + 1e-7)


@torch.no_grad()
def wavlm_feats(model, x, dev):
    parts = []
    for s in range(0, len(x), CHUNK):
        seg = x[s:s + CHUNK]
        if len(seg) < 400:  # under 25 ms: too short for one frame
            continue
        hs = model(torch.from_numpy(np.ascontiguousarray(seg))[None].to(dev), output_hidden_states=True).hidden_states
        parts.append(torch.stack([hs[i][0] for i in LAYERS], 1))  # (frames, 3, 768)
    h = torch.cat(parts)
    n = max(1, len(h) // POOL)
    h = h[: n * POOL].reshape(n, POOL, len(LAYERS), -1).mean(1) if len(h) >= POOL else h.mean(0, keepdim=True)
    return h.half().cpu().numpy()


@torch.no_grad()
def aud_scores(model, x, dev):
    x = x[: 60 * 16000]  # whole-clip score; cap at 60 s
    y = model(torch.from_numpy(norm(x))[None].to(dev))[0].float().cpu().numpy()
    return y  # arousal, dominance, valence


def jobs(limit):
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")) if r["dataset"] not in SKIP]
    if limit:
        rows = [r for s in ("train", "val", "test") for r in [x for x in rows if x["split"] == s][:limit]]
    keep = {r["path"] for r in rows}
    out = [(r["path"], "clean", r["path"]) for r in rows]
    for p in csv.DictReader(open(DATA / "phone_copies.csv", encoding="utf-8")):
        if p["path"] in keep:
            out.append((p["path"], p["copy"], p["phone_path"]))
    return rows, out


class Clips(torch.utils.data.Dataset):
    def __init__(self, items):
        self.items = items

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        src = DATA / self.items[i][2]
        try:
            return i, (_load(src) if src.exists() else np.zeros(0, np.float32))
        except Exception:
            return i, np.zeros(0, np.float32)


def run(items, fn, workers):
    dl = torch.utils.data.DataLoader(Clips(items), batch_size=None, num_workers=workers, prefetch_factor=8)
    t = time.time()
    for k, (i, x) in enumerate(dl):
        fn(i, x.numpy() if torch.is_tensor(x) else x)
        if (k + 1) % 2000 == 0:
            el = time.time() - t
            print(f"  {k + 1}/{len(items)}  {el / 60:.1f} min, ~{el / (k + 1) * (len(items) - k - 1) / 60:.0f} min left",
                  flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    dev = "cuda"
    rows, items = jobs(a.limit)
    empty = []

    # 1) audEERING on clean clips
    aud_csv = OUT / ("audeering_trial.csv" if a.limit else "audeering.csv")
    done = set()
    if aud_csv.exists():
        done = {r["path"] for r in csv.DictReader(open(aud_csv, encoding="utf-8"))}
    todo = [(r["path"], "clean", r["path"]) for r in rows if r["path"] not in done]
    print(f"audEERING: {len(todo)} clean clips to score ({len(done)} already done)", flush=True)
    if todo:
        aud = EmotionModel.from_pretrained(AUD).to(dev).eval()
        OUT.mkdir(parents=True, exist_ok=True)
        new = not aud_csv.exists()
        fh = open(aud_csv, "a", newline="", encoding="utf-8")
        w = csv.writer(fh)
        if new:
            w.writerow(["path", "arousal", "dominance", "valence"])

        def score(i, x):
            if len(x) < 400:
                empty.append(todo[i][0])
                return
            y = aud_scores(aud, x, dev)
            w.writerow([todo[i][0]] + [f"{v:.4f}" for v in y])

        run(todo, score, a.workers)
        fh.close()
        del aud
        torch.cuda.empty_cache()

    # 2) WavLM on clean clips and phone copies
    def dst(it):
        return OUT / "wavlm" / it[1] / Path(it[0]).with_suffix(".npy")

    todo = [it for it in items if not dst(it).exists()]
    print(f"WavLM: {len(todo)} of {len(items)} files to do", flush=True)
    if todo:
        wl = WavLMModel.from_pretrained(WAVLM).to(dev).eval()

        def feat(i, x):
            if len(x) < 400:
                empty.append(f"{todo[i][1]}:{todo[i][0]}")
                return
            d = dst(todo[i])
            d.parent.mkdir(parents=True, exist_ok=True)
            np.save(d, wavlm_feats(wl, x, dev))

        run(todo, feat, a.workers)

    print(f"done. empty/unreadable skipped: {len(empty)}")
    for e in empty[:10]:
        print("  ", e)


if __name__ == "__main__":
    main()
