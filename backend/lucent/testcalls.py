"""Practice calls built straight from audio files, for the locked test quarters (12 Dec).

simcalls.py builds calls from saved features, which the test set does not have (it was never touched).
This builds the same kind of call (varied timing, 5 storylines, same-person clips only, one phone condition
per call in turn) but measures clip length from the audio file header. It opens no audio samples.
Fixed seed, so the same quarter gives the same calls every time.

Bias guards (checked by `python -I scripts/check_test_calls.py`):
  - the storyline order is shifted per person, so no storyline is over-used by the first people;
  - the calm opening is 5-60 s and every story part has a wide random length, so a state change is not
    tied to a fixed second of the call;
  - the same clip is never used twice in a row.
"""
import csv
import os
import random
from collections import defaultdict
from pathlib import Path

import soundfile as sf

from lucent.simcalls import EVAL_VERSIONS, STATES, TIMINGS

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT.parent / "data"           # git-ignored; backend/data is a link to the same folder on some machines
if not (DATA / "splits.csv").exists():
    DATA = ROOT / "data"


# Datasets dropped from the locked test on 12 Dec, after quarter 1 (see PLAN.md and DATASETS.md section 9):
# BhavVani test clips have wrong labels (movie clips, sound effects, cut words, one word labelled distressed).
EXCLUDED_FROM_TEST = {"bhavvani"}


def people_of_part(part, parts_csv=None):
    """(dataset, speaker) of the people who make calls in quarter `part` (data/test_parts.csv)."""
    rows = csv.DictReader(open(parts_csv or DATA / "test_parts.csv", encoding="utf-8"))
    return {(r["dataset"], r["speaker"]) for r in rows
            if r["part"] == str(part) and r["calls"] == "1" and r["dataset"] not in EXCLUDED_FROM_TEST}


def pools_for(split, people=None):
    """speaker -> {state: [clip paths]} for call-eligible people (>= 6 calm, and >= 2 angry or distressed)."""
    pools = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(DATA / os.environ.get("LUCENT_SPLITS", "splits.csv"), encoding="utf-8")):
        if r["split"] != split or r["state"] not in STATES:
            continue
        key = (r["dataset"], r["speaker"])
        if people is None or key in people:
            if (DATA / r["path"]).exists():
                pools[key][r["state"]].append(r["path"])
    return {k: dict(v) for k, v in pools.items()
            if len(v.get("calm", [])) >= 6 and (len(v.get("angry", [])) >= 2 or len(v.get("distressed", [])) >= 2)}


def _seconds(path, cache):
    if path not in cache:
        cache[path] = sf.info(DATA / path).duration
    return cache[path]


def make_call(rng, speaker, pool, story, version, cache, timing="varied"):
    """One call: {"speaker", "story", "clips": [(path, state, version)], "segments": [(state, from_s, to_s)]}."""
    stories, opening = TIMINGS[timing]
    clips, segments, t = [], [], 0.0
    for state, lo, hi in [opening] + stories[story]:
        target, start, last = rng.uniform(lo, hi), t, None
        while t - start < target:
            p = rng.choice([c for c in pool[state] if c != last] or pool[state])
            last = p
            clips.append((p, state, version))
            t += _seconds(p, cache)
        if segments and segments[-1][0] == state:
            segments[-1] = (state, segments[-1][1], t)
        else:
            segments.append((state, start, t))
    return {"speaker": list(speaker), "story": story, "clips": clips, "segments": segments}


def calls_from_audio(split, people=None, per_speaker=12, seed=0, timing="varied", tag=""):
    stories = TIMINGS[timing][0]
    names = list(stories)
    rng = random.Random(f"audio-calls-{split}-{seed}-{timing}{tag}")
    cache, calls, k = {}, [], 0
    for spk, pool in sorted(pools_for(split, people).items()):
        ok = [n for n in names if all(len(pool.get(st, [])) >= 2 for st, _, _ in stories[n])]
        shift = rng.randrange(len(ok))            # a different storyline first for each person
        for j in range(per_speaker):
            calls.append(make_call(rng, spk, pool, ok[(j + shift) % len(ok)], EVAL_VERSIONS[k % 3], cache, timing))
            k += 1
    return calls


def test_calls(part, per_speaker=12, seed=0):
    return calls_from_audio("test", people_of_part(part), per_speaker, seed)
