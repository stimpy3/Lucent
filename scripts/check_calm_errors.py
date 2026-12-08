"""Two quick checks on wrong 'distressed' readings in calm parts of the validation practice calls.

1. Joins: are wrong seconds bunched just after a join between two glued clips? If so, part of the
   false handoffs comes from how practice calls are built, not from the model.
2. Sources: which calm clips (dataset, acted emotion, phone condition) get read as distressed?

Uses the cached per-second readings of models/calls_gru_varied_s42 (validation only; test never loaded).
  python -I scripts/check_calm_errors.py  ->  docs/report/calm_errors.json
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.simcalls import feat_path  # noqa: E402
from tune_latch import bad_flags, close_time, first_distress, readings  # noqa: E402

MODEL = ROOT / "models" / "calls_gru_varied_s42"
OUT = ROOT / "docs" / "report" / "calm_errors.json"


def main():
    calls, probs = readings(MODEL, "varied")
    emo = {r["path"]: r["emotion"] for r in csv.DictReader(open(ROOT / "data" / "splits.csv", encoding="utf-8"))}
    steps = {}

    def n_steps(v, p):
        if (v, p) not in steps:
            steps[(v, p)] = np.load(feat_path(v, p), mmap_mode="r").shape[0]
        return steps[(v, p)]

    by_gap = defaultdict(lambda: [0, 0])      # seconds since last join -> [wrong, total]
    by_src = defaultdict(lambda: [0, 0])      # (dataset, emotion) -> [wrong, total]
    by_cond = defaultdict(lambda: [0, 0])
    trip_gap = []                             # for false handoffs: seconds since join at the tripping second
    for c, p in zip(calls, probs):
        ends, owner, t = [], [], 0
        for path, state, v in c["clips"]:
            t += n_steps(v, path)
            ends.append(t)
            owner.append((path, state, v))
        starts = [0] + ends[:-1]
        bad = bad_flags(p, 0.5, 0.0)[0]
        tt = close_time(bad, 2, 3)
        f = first_distress(c)
        false_at = tt if tt is not None and (f is None or tt < f) else None
        for i in range(len(p)):
            last = 10 * i + 9                                    # last 0.1 s step this reading has heard
            k = int(np.searchsorted(ends, last, side="right"))
            if k >= len(owner):
                continue
            path, state, v = owner[k]
            if state != "calm":
                continue
            gap = (last - starts[k]) / 10                          # seconds since this clip started
            wrong = int(p[i].argmax() == 2)
            g = min(int(gap), 3)
            by_gap[g][0] += wrong
            by_gap[g][1] += 1
            src = (path.split("/")[0], emo.get(path, "?"))
            by_src[src][0] += wrong
            by_src[src][1] += 1
            by_cond[v][0] += wrong
            by_cond[v][1] += 1
            if false_at is not None and i == false_at - 1:
                trip_gap.append(gap)

    fmt = lambda d: {str(k): {"wrong": w, "seconds": n, "rate": round(w / n, 4)} for k, (w, n) in sorted(d.items())}  # noqa: E731
    out = {"model": MODEL.name, "what": "calm seconds read as distressed (top reading), validation practice calls",
           "by_seconds_since_join": fmt(by_gap), "by_source": fmt(by_src), "by_phone_condition": fmt(by_cond),
           "false_handoff_trip_seconds_since_join": {"n": len(trip_gap),
                                                     "under_1s": sum(g < 1 for g in trip_gap),
                                                     "1_to_2s": sum(1 <= g < 2 for g in trip_gap),
                                                     "2s_plus": sum(g >= 2 for g in trip_gap)}}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
