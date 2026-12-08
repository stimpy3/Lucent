"""Quick test of a simple personal baseline, on the model's saved readings (no retraining).

Idea: judge each borrower against their own first W seconds. After W seconds, every reading is divided
by that person's average reading over the first W seconds and re-normalised (a per-caller prior
correction). So a voice that always sounds a bit 'distressed' no longer counts as distressed; only a
CHANGE from their own normal does. The first W seconds use raw readings. The latch rule is unchanged
(unsure < 50%, any distressed, 2 of 3), so no new dial is tuned. W = 10 s was decided before running;
5 and 20 s are shown only to see how sensitive it is.

Safety test: in the practice calls the opening is always calm, which flatters this method. So we also
build "starts distressed" calls: the distress calls cut to begin at the first distressed second, re-run
through the model (its memory starts fresh), and check whether distress is still caught.

  python -I scripts/test_personal_baseline.py  ->  docs/report/personal_baseline_quick.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from tune_latch import bad_flags, close_time, first_distress, halves, readings  # noqa: E402

MODEL = ROOT / "models" / "calls_gru_varied_s42"
OUT = ROOT / "docs" / "report" / "personal_baseline_quick.json"


def adjust(p, w):
    if w == 0 or len(p) <= w:
        return p
    b = p[:w].mean(0) + 1e-4
    q = p.copy()
    q[w:] = p[w:] / b
    q[w:] /= q[w:].sum(1, keepdims=True)
    return q


def score(calls, probs, w, which=None):
    false = caught = n_dist = missed_after_false = 0
    for i, (c, p) in enumerate(zip(calls, probs)):
        if which is not None and i not in which:
            continue
        t = close_time(bad_flags(adjust(p, w), 0.5, 0.0)[0], 2, 3)
        f = first_distress(c)
        if t is not None and (f is None or t < f):
            false += 1
        elif f is not None:
            n_dist += 1
            caught += int(t is not None)
    return {"false": false, "distress_calls_not_already_handed_off": n_dist, "caught": caught,
            "caught_rate": round(caught / max(n_dist, 1), 4)}


def starts_distressed(calls):
    """Distress calls cut to start at the first distressed second; fresh model readings."""
    import torch
    from lucent.simcalls import load_call
    from train_calls import load_call_model, predict
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_call_model(MODEL, dev)
    out = []
    for c in calls:
        f = first_distress(c)
        if f is None:
            continue
        x, _, _ = load_call(c)
        start = int(round(f * 10))
        out.append(predict(model, x[start:], "stream", dev))
    return out


def main():
    calls, probs = readings(MODEL, "varied")
    ia, ib = halves(calls)
    res = {"model": MODEL.name, "rule": "unsure < 50%, any distressed, 2 of 3 (unchanged)", "practice_calls": {}}
    for w in (0, 5, 10, 20):
        r = score(calls, probs, w)
        r["caught_half_A"] = score(calls, probs, w, ia)["caught_rate"]
        r["caught_half_B"] = score(calls, probs, w, ib)["caught_rate"]
        # calls whose calm opening is shorter than the baseline window (window includes non-calm speech)
        short = {i for i, c in enumerate(calls) if first_distress(c) is not None and first_distress(c) < w}
        r["short_opening_calls"] = len(short)
        r["short_opening_caught"] = score(calls, probs, w, short)["caught_rate"] if short else None
        res["practice_calls"][f"window_{w}s" if w else "no_baseline"] = r
    sd = starts_distressed(calls)
    res["starts_distressed_calls"] = {"calls": len(sd)}
    for w in (0, 5, 10, 20):
        hit = sum(close_time(bad_flags(adjust(p, w), 0.5, 0.0)[0], 2, 3) is not None for p in sd)
        res["starts_distressed_calls"][f"window_{w}s" if w else "no_baseline"] = {
            "caught": hit, "caught_rate": round(hit / len(sd), 4)}
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
