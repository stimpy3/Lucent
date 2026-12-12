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

import os

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FEATS = DATA / "feats" / os.environ.get("LUCENT_FEATS", "wavlm")  # e2v_large: emotion2vec+ features (9 Dec)
STATES = ["calm", "angry", "distressed"]
STORIES = {
    "calm": [("calm", 30, 50)],
    "angry": [("angry", 8, 20), ("calm", 10, 20)],
    "distress": [("distressed", 10, 25)],
    "angry_distress": [("angry", 8, 20), ("distressed", 10, 25)],
}
OPENING = ("calm", 15, 25)
# "varied" timing (added 8 Dec): the first call GRU learned WHEN distress usually starts (~20 s
# into a call, right after the fixed 15-25 s opening) and began reading calm people as distressed
# from ~15 s on, whatever their voice. Varied calls make the timing useless as a clue.
OPENING_VARIED = ("calm", 5, 60)
STORIES_VARIED = {
    "calm": [("calm", 20, 90)],
    "angry": [("angry", 8, 30), ("calm", 10, 40)],
    "distress": [("distressed", 10, 30)],
    "angry_distress": [("angry", 8, 30), ("distressed", 10, 30)],
    "distress_calm": [("distressed", 10, 25), ("calm", 10, 30)],
}
# "long" timing (added 9 Dec, branch e2v-features-gru): a live mic test played a ~100 s argument and
# then a calm voice; the GRU held "angry" throughout and then read the calm voice as distressed
# (docs/MODEL.md). Varied calls never had anger past 30 s, and "quieter after anger"
# was labelled distressed in half of them. "long" stretches anger to 120 s in every story that has
# it (so anger length is no clue to what follows), and adds anger that fades to calm and comes back.
STORIES_LONG = {
    "calm": [("calm", 20, 90)],
    "angry": [("angry", 8, 120), ("calm", 10, 60)],
    "angry_calm_angry": [("angry", 8, 60), ("calm", 10, 40), ("angry", 8, 60)],
    "distress": [("distressed", 10, 30)],
    "angry_distress": [("angry", 8, 120), ("distressed", 10, 30)],
    "distress_calm": [("distressed", 10, 25), ("calm", 10, 30)],
}
# Check set only (validation, never trained on): long anger, then calm. Any handoff is false.
STORIES_LONGCHECK = {"long_angry_calm": [("angry", 60, 120), ("calm", 20, 40)]}
TIMINGS = {"fixed": (STORIES, OPENING), "varied": (STORIES_VARIED, OPENING_VARIED),
           "long": (STORIES_LONG, OPENING_VARIED), "longcheck": (STORIES_LONGCHECK, ("calm", 5, 30))}
EVAL_VERSIONS = ["amrnb_clean", "amrnb_20", "amrnb_10"]
TRAIN_VERSIONS = ["clean", "train1", "train2"]
SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan", "omg"}


def feat_path(version, path):
    return FEATS / version / Path(path).with_suffix(".npy")


def build_pools(split, exclude=frozenset()):
    """speaker -> {state: [clip paths]} for people with >= 6 calm clips and some angry or distressed.
    exclude: clip paths left out (e.g. label-noise check, 8 Dec)."""
    pools = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(DATA / os.environ.get("LUCENT_SPLITS", "splits.csv"), encoding="utf-8")):
        if r["split"] != split or r["dataset"] in SKIP or r["state"] not in STATES:
            continue
        if feat_path("clean", r["path"]).exists() and r["path"] not in exclude:
            pools[(r["dataset"], r["speaker"])][r["state"]].append(r["path"])
    return {k: dict(v) for k, v in pools.items()
            if len(v.get("calm", [])) >= 6 and (len(v.get("angry", [])) >= 2 or len(v.get("distressed", [])) >= 2)}


def _steps(path):
    return np.load(feat_path("clean", path), mmap_mode="r").shape[0]


def make_call(rng, speaker, pool, story=None, version=None, lengths=None, timing="fixed"):
    """Return a call spec: {"speaker", "story", "clips": [(path, state, version)], "segments"}.
    Segment = (state, first second, last second) of the true storyline."""
    lengths = lengths if lengths is not None else {}
    stories, opening = TIMINGS[timing]
    options = [s for s, parts in stories.items() if all(len(pool.get(st, [])) >= 2 for st, _, _ in parts)]
    story = story if story in options else rng.choice(options)
    clips, segments, t = [], [], 0.0
    for state, lo, hi in [opening] + stories[story]:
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


def fixed_calls(split, per_speaker=12, seed=0, timing="fixed"):
    """The same calls every time (for validation/test): storylines rotate, phone conditions rotate.
    timing="varied" gives a different, harder set (random opening 5-60 s, 5 storylines)."""
    rng = random.Random(f"calls-{split}-{seed}" + ("" if timing == "fixed" else f"-{timing}"))
    pools = build_pools(split)
    stories = TIMINGS[timing][0]
    names = list(stories)
    calls, k = [], 0
    for spk in sorted(pools):
        ok = [n for n in names if all(len(pools[spk].get(st, [])) >= 2 for st, _, _ in stories[n])]
        if not ok:
            continue
        for j in range(per_speaker):
            story = names[j % len(names)]
            calls.append(make_call(rng, spk, pools[spk], story=story, version=EVAL_VERSIONS[k % 3], timing=timing))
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
