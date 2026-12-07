"""Simulated calls: one person's clips stitched into a ~40-70 s call whose emotion changes.

Why: real collection calls change over time (calm, then upset). Acted clips hold one emotion for
~3 s. Stitching the same person's clips lets us test (and train) memory, alert speed, flip-flops,
false alarms and the latch end to end.

A call = opening calm (15-25 s, the person's "normal") + one storyline:
    calm            stays calm (false-alarm check)
    angry           calm -> angry -> calm
    distress        calm -> distressed
    angry_distress  calm -> angry -> distressed
Storylines a person has no clips for are skipped. All clips are the same person's, from one split.
Phone line: training picks clean/train1/train2 per clip (training copies already vary per clip);
validation/test use one mobile-line condition per call (no noise / 20 dB / 10 dB, in turn).

Calls are stitched from saved WavLM features (data/feats/wavlm), not audio, so they are free to
make. Limit: WavLM never heard the join between clips, and joins are sudden (no pause); the
audio-level demo call checks the real thing.
"""
import csv
import random
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FEATS = DATA / "feats" / "wavlm"
STATES = ["calm", "angry", "distressed"]
STORIES = {
    "calm": [("calm", 30, 50)],
    "angry": [("angry", 8, 20), ("calm", 10, 20)],
    "distress": [("distressed", 10, 25)],
    "angry_distress": [("angry", 8, 20), ("distressed", 10, 25)],
}
OPENING = ("calm", 15, 25)
EVAL_VERSIONS = ["amrnb_clean", "amrnb_20", "amrnb_10"]
TRAIN_VERSIONS = ["clean", "train1", "train2"]
SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan", "omg"}


def feat_path(version, path):
    return FEATS / version / Path(path).with_suffix(".npy")


def build_pools(split):
    """speaker -> {state: [clip paths]} for people with >= 6 calm clips and some angry or distressed."""
    pools = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")):
        if r["split"] != split or r["dataset"] in SKIP or r["state"] not in STATES:
            continue
        if feat_path("clean", r["path"]).exists():
            pools[(r["dataset"], r["speaker"])][r["state"]].append(r["path"])
    return {k: dict(v) for k, v in pools.items()
            if len(v.get("calm", [])) >= 6 and (len(v.get("angry", [])) >= 2 or len(v.get("distressed", [])) >= 2)}


def _steps(path):
    return np.load(feat_path("clean", path), mmap_mode="r").shape[0]


def make_call(rng, speaker, pool, story=None, version=None, lengths=None):
    """Return a call spec: {"speaker", "story", "clips": [(path, state, version)], "segments"}.
    Segment = (state, first second, last second) of the true storyline."""
    lengths = lengths if lengths is not None else {}
    options = [s for s, parts in STORIES.items() if all(len(pool.get(st, [])) >= 2 for st, _, _ in parts)]
    story = story if story in options else rng.choice(options)
    clips, segments, t = [], [], 0.0
    for state, lo, hi in [OPENING] + STORIES[story]:
        target, start, last = rng.uniform(lo, hi), t, None
        while t - start < target:
            cands = [p for p in pool[state] if p != last] or pool[state]
            p = rng.choice(cands)
            last = p
            v = version or rng.choice(TRAIN_VERSIONS)
            if not feat_path(v, p).exists():
                v = "clean"
            n = lengths.get(p) or _steps(p)
            lengths[p] = n
            clips.append((p, state, v))
            t += n / 10
        if segments and segments[-1][0] == state:
            segments[-1] = (state, segments[-1][1], t)
        else:
            segments.append((state, start, t))
    return {"speaker": list(speaker), "story": story, "clips": clips, "segments": segments}


def fixed_calls(split, per_speaker=12, seed=0):
    """The same calls every time (for validation/test): storylines rotate, phone conditions rotate."""
    rng = random.Random(f"calls-{split}-{seed}")
    pools = build_pools(split)
    calls, k = [], 0
    for spk in sorted(pools):
        for j in range(per_speaker):
            story = list(STORIES)[j % len(STORIES)]
            calls.append(make_call(rng, spk, pools[spk], story=story, version=EVAL_VERSIONS[k % 3]))
            k += 1
    return calls


def load_call(call, av_lookup=None):
    """Features (steps, 3, 768) float32, state per step, energy/mood per step (nan if unknown)."""
    xs, ys, avs = [], [], []
    for p, state, v in call["clips"]:
        x = np.load(feat_path(v, p)).astype(np.float32)
        xs.append(x)
        ys.append(np.full(len(x), STATES.index(state)))
        av = (av_lookup or {}).get(p, (np.nan, np.nan))
        avs.append(np.tile(np.array(av, np.float32), (len(x), 1)))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(avs)
