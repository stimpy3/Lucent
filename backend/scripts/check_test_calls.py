"""Is each test quarter a fair sample of the full test? Reads call specs only: no model, no scores.
  python -I scripts/check_test_calls.py
Prints, per quarter and for all four together: people, calls, language, gender, storyline, first-distress
second by storyline, call length, share of distressed seconds. Opens audio file headers (lengths) only."""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.testcalls import DATA, test_calls  # noqa: E402
from tune_latch import first_distress  # noqa: E402

info = {(r["dataset"], r["speaker"]): r for r in csv.DictReader(open(DATA / "test_parts.csv", encoding="utf-8"))}


def share(counter):
    n = sum(counter.values()) or 1
    return {k: f"{100 * v / n:.0f}%" for k, v in sorted(counter.items())}


def describe(calls):
    lang = Counter(info[tuple(c["speaker"])]["language"] for c in calls)
    gen = Counter(info[tuple(c["speaker"])]["gender"] for c in calls)
    story = Counter(c["story"] for c in calls)
    length = [c["segments"][-1][2] for c in calls]
    dist = [sum(b - a for s, a, b in c["segments"] if s == "distressed") / c["segments"][-1][2] for c in calls]
    onset = defaultdict(list)
    for c in calls:
        f = first_distress(c)
        if f is not None:
            onset[c["story"]].append(f)
    return {"calls": len(calls), "people": len({tuple(c["speaker"]) for c in calls}), "language": share(lang),
            "gender": share(gen), "story": share(story),
            "call_seconds p10/median/p90": [round(float(np.percentile(length, q))) for q in (10, 50, 90)],
            "distressed share of call (mean)": f"{100 * np.mean(dist):.0f}%",
            "first-distress second, p10/median/p90, by story": {s: [round(float(np.percentile(v, q))) for q in (10, 50, 90)]
                                                                for s, v in sorted(onset.items())}}


def main():
    parts = {k: test_calls(k) for k in (1, 2, 3, 4)}
    for k, c in parts.items():
        print(f"\n== quarter {k}"); [print(f"  {a}: {b}") for a, b in describe(c).items()]
    print("\n== all four quarters"); [print(f"  {a}: {b}") for a, b in describe([c for v in parts.values() for c in v]).items()]


if __name__ == "__main__":
    main()
