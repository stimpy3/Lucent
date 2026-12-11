"""Training windows for the crying add-on (10 Dec; docs/HOW_IT_WORKS.md section 14, "crying in calls").

3 s windows: 3000 adult crying / 3000 child crying / 4000 none, mostly mixed under calm CREMA-D talk
(crying at -10..+5 dB vs the talk, at least 1.5 s of it inside the window; 20% alone over faint hiss).
Crying comes from the hand labels in data/listen_crying/labels.csv (F = adult, K = child), train split only,
and only from recordings with NO validation clip. Other sounds: VocalSound + Nonspeech7k train.
Saved per window: X = tagger's 527 scores, E = emotion2vec+ large pooled over the window (3 x 1024),
y = class, G = source recording (for grouped folds).
  python -I scripts/cry_addon_data.py <repo> data/cry_addon/train.npz"""
import csv, re, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(sys.argv[1]); sys.path.insert(0, str(ROOT)); DATA = ROOT / "data"; SR = 16000; W = 3 * SR
from lucent.tagger import SoundTagger
import contextlib, io
from lucent.pipeline import E2VGruDetector
rng = np.random.default_rng(77)
cache = {}


def load(p):
    if p not in cache:
        w, sr = sf.read(DATA / p, dtype="float32", always_2d=True); w = w.mean(1)
        cache[p] = resample_poly(w, SR, sr).astype(np.float32) if sr != SR else w
    return cache[p]


def rms(x):
    x = x[np.abs(x) > 0.02 * (np.abs(x).max() + 1e-9)]
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9) if len(x) else 1e-9


DROP = {"416615", "168686"}
lab = [r for r in csv.DictReader(open(DATA / "listen_crying/labels.csv", encoding="utf-8")) if r["source"] not in DROP]
val_recs = {r["source"] for r in lab if r["split"] == "val"}
cry = {"F": defaultdict(list), "K": defaultdict(list)}
for r in lab:
    if r["label"] in cry and r["split"] == "train" and r["source"] not in val_recs:
        cry[r["label"]][r["source"]].append(r["path"])
print({k: (len(v), sum(map(len, v.values()))) for k, v in cry.items()}, flush=True)

speech, other = [], []
OTHER = {("vocalsound", e) for e in ("cough", "laughter", "sigh", "sneeze", "sniff", "throatclearing")} | \
        {("nonspeech7k", e) for e in ("breath", "cough", "laugh", "sneeze", "yawn")}
for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")):
    if r["split"] != "train":
        continue
    if r["dataset"] == "crema-d":
        speech.append(r["path"])
    elif (r["dataset"], r["emotion"]) in OTHER:
        other.append(r["path"])


def pick_rec(d):
    """Each recording equally likely (so one big recording can't dominate), then a clip from it."""
    s = list(d)[rng.integers(len(d))]; return d[s][rng.integers(len(d[s]))], s


def talk():
    out = []
    while sum(map(len, out)) < W + SR:
        out.append(load(speech[rng.integers(len(speech))])); out.append(np.zeros(int(SR * rng.uniform(.1, .8)), np.float32))
    x = np.concatenate(out); i = rng.integers(len(x) - W); return x[i:i + W].copy()


def add(base, clip, gain_db):
    ref = rms(base) if np.abs(base).max() > 0 else 0.05
    clip = clip[:W] * (ref / rms(clip)) * 10 ** (gain_db / 20)
    need = min(len(clip), int(1.5 * SR))                    # at least 1.5 s (or the whole clip) inside the window
    i = rng.integers(0, max(1, W - need + 1))
    seg = clip[:W - i]; base[i:i + len(seg)] += seg; return base


def window(cls):
    no_speech = rng.random() < 0.2
    base = np.zeros(W, np.float32) if no_speech else talk()
    if no_speech:
        base += rng.normal(0, 0.003, W).astype(np.float32)
    g = rng.uniform(-10, 5) if not no_speech else rng.uniform(20, 35)   # alone: well above the faint hiss
    if cls == "none":
        if no_speech or rng.random() < 0.5:
            base = add(base, load(other[rng.integers(len(other))]), g)
    else:
        p, src = pick_rec(cry["F" if cls == "adult" else "K"]); base = add(base, load(p), g)
        return base / max(1.0, np.abs(base).max() / 0.95), src
    return base / max(1.0, np.abs(base).max() / 0.95), "none"


N = {"adult": 3000, "child": 3000, "none": 4000}
t = SoundTagger(); X, y, G, E = [], [], [], []
with contextlib.redirect_stdout(io.StringIO()):
    fx = E2VGruDetector(ROOT / "models" / "calls_e2v_s42", m=0.4).fx; t0 = time.time()
for cls, n in N.items():
    for k in range(n):
        w, src = window(cls); X.append(t.all_scores(w).astype(np.float32)); y.append(cls); G.append(src)
        E.append(fx.frames(w).mean(0).reshape(-1).float().cpu().numpy().astype(np.float16))
    print(cls, "done", f"{time.time() - t0:.0f}s", flush=True)
np.savez_compressed(sys.argv[2], X=np.array(X), y=np.array(y), G=np.array(G), E=np.array(E))
