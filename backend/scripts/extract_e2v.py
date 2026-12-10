"""emotion2vec+ features for our own GRU (branch e2v-features-gru, 9 Dec).

Why: v1 (WavLM + our GRU, trained on acted clips) read a calm person on a laptop mic as distressed;
emotion2vec+ large (fine-tuned on ~42.5k hours of real speech) read him right (docs/ARCHITECTURE.md
section 14). Test: keep our GRU and training, but let it listen through emotion2vec+ instead of WavLM.

Same layout as scripts/extract_features.py, so the training code only needs a different folder:
    data/feats/e2v_large/<copy>/<original path>.npy, float16, shape (steps, 3, 1024)
    one step per 0.1 s (50 Hz frames averaged in fives); layers = output of block 4, block 6
    (of 8) and the final normed output (the one emotion2vec+'s own classifier reads).
Input is layer-normed over the whole piece, as emotion2vec+ itself does (cfg.normalize = True),
so loudness does not matter.

Train and validation clips only (copies: train = clean/train1/train2, val = clean + amrnb_*).
The test set stays locked. Already-made files are skipped, so it is safe to stop and rerun.
    python -I scripts/extract_e2v.py --limit 20   # trial
    python -I scripts/extract_e2v.py
"""
import argparse
import csv
import sys
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn.functional as F  # noqa: E402
from transformers import WavLMModel  # noqa: E402,F401  (import before the librosa stub)

sys.modules.setdefault("librosa", types.ModuleType("librosa"))  # FunASR imports it; we pass arrays
from funasr import AutoModel  # noqa: E402
from phone_sim import DATA, _load  # noqa: E402

SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan"}
BLOCKS = (3, 5)          # 0-based: outputs of block 4 and block 6 of 8, plus the final normed output
POOL = 5                 # 5 x 20 ms = 0.1 s per step
CHUNK = 20 * 16000
OUT = DATA / "feats" / "e2v_large"
MODEL = "emotion2vec/emotion2vec_plus_large"


class E2VFeats:
    def __init__(self, dev):
        self.net = AutoModel(model=MODEL, hub="hf", disable_update=True, device=dev).model.eval()
        self.dev = dev
        self.extra = self.net.modality_encoders["AUDIO"].modality_cfg.num_extra_tokens
        self.grab = {}
        for b in BLOCKS:
            self.net.blocks[b].register_forward_hook(lambda mod, i, o, b=b: self.grab.__setitem__(b, o[0]))

    @torch.no_grad()
    def frames(self, x):
        """(frames at 50 Hz, 3, 1024) for one piece of audio."""
        s = torch.from_numpy(np.ascontiguousarray(x, dtype=np.float32)).to(self.dev)
        s = F.layer_norm(s, s.shape).view(1, -1)
        r = self.net.extract_features(s, padding_mask=None)
        mids = [self.grab[b][0, self.extra:] for b in BLOCKS]
        return torch.stack(mids + [r["x"][0]], 1)

    def __call__(self, x):
        parts = [self.frames(x[s:s + CHUNK]) for s in range(0, len(x), CHUNK) if len(x[s:s + CHUNK]) >= 800]
        h = torch.cat(parts)
        n = max(1, len(h) // POOL)
        h = h[: n * POOL].reshape(n, POOL, h.shape[1], -1).mean(1) if len(h) >= POOL else h.mean(0, keepdim=True)
        return h.half().cpu().numpy()


def jobs(limit):
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] not in SKIP and r["split"] in ("train", "val")]
    if limit:
        rows = [r for s in ("train", "val") for r in [x for x in rows if x["split"] == s][:limit]]
    keep = {r["path"] for r in rows}
    out = [(r["path"], "clean", r["path"]) for r in rows]
    for p in csv.DictReader(open(DATA / "phone_copies.csv", encoding="utf-8")):
        if p["path"] in keep:
            out.append((p["path"], p["copy"], p["phone_path"]))
    return out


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--live", action="store_true",
                    help="cut features the way a live call does (slower); folder e2v_large_live, train with LUCENT_FEATS=e2v_large_live")
    a = ap.parse_args()
    items = jobs(a.limit)

    out = OUT.with_name("e2v_large_live") if a.live else OUT

    def dst(it):
        return out / it[1] / Path(it[0]).with_suffix(".npy")

    todo = [it for it in items if not dst(it).exists()]
    print(f"emotion2vec+: {len(todo)} of {len(items)} files to do", flush=True)
    if not todo:
        return
    fx = E2VFeats("cuda" if torch.cuda.is_available() else "cpu")
    if a.live:
        from lucent.pipeline import live_features
    dl = torch.utils.data.DataLoader(Clips(todo), batch_size=None, num_workers=a.workers, prefetch_factor=8)
    empty, t = [], time.time()
    for k, (i, x) in enumerate(dl):
        x = x.numpy() if torch.is_tensor(x) else x
        if len(x) < 800:
            empty.append(f"{todo[i][1]}:{todo[i][0]}")
            continue
        d = dst(todo[i])
        d.parent.mkdir(parents=True, exist_ok=True)
        h = live_features(fx.frames, x) if a.live else fx(x)
        if h is None:       # no second of it counts as speech
            empty.append(f"{todo[i][1]}:{todo[i][0]}")
            continue
        np.save(d, h.astype(np.float16))
        if (k + 1) % 2000 == 0:
            el = time.time() - t
            print(f"  {k + 1}/{len(todo)}  {el / 60:.1f} min, ~{el / (k + 1) * (len(todo) - k - 1) / 60:.0f} min left",
                  flush=True)
    print(f"done. empty/unreadable skipped: {len(empty)}")
    for e in empty[:10]:
        print("  ", e)


if __name__ == "__main__":
    main()
