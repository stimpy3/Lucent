"""Confirm the 'distressed lean' result (8 Dec) on fresh practice calls.

The lean m scales the distressed reading (then renormalised); m < 1 = the model says "distressed" less.
Pick m on one half of the 24 validation people using the ORIGINAL 288 calls (seed 0): the fewest false
handoffs with >= 95% of audible distress caught there. Then score that m on the OTHER half of the people,
on NEW calls (seeds 1-4: new clip orders, timings, phone conditions; 4 x 288 = 1,152 calls). Both ways round.
Audible ("clean") distress = distress calls whose distress clips listeners did not mostly hear as calm
(CREMA-D voice-only votes; other datasets have no votes and always count). Decision 8 Dec, HOW_IT_WORKS section 6.
Limit: same 24 people and the same clip pool, so this removes call-sampling luck, not person luck.
  python -I scripts/confirm_lean.py models/calls_gru_varied_s42 [more models]  ->  docs/report/confirm_lean.json
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.simcalls import fixed_calls, load_call  # noqa: E402
from compare_call_models import handoff  # noqa: E402
from train_calls import load_call_model, predict  # noqa: E402
from tune_latch import first_distress, halves, readings  # noqa: E402

OUT = ROOT / "docs" / "report" / "confirm_lean.json"
LEANS = np.geomspace(0.01, 5, 55)
NEW_SEEDS = [1, 2, 3, 4]
VOTES = {r["FileName"]: r["VoiceVote"] for r in
         csv.DictReader(open(ROOT / "data" / "crema-d" / "processedResults" / "summaryTable.csv", encoding="utf-8"))}


def heard_calm(call):
    h = [VOTES.get(Path(p).stem, "?") in ("N", "H") for p, st, _ in call["clips"]
         if st == "distressed" and p.startswith("crema-d/")]
    return bool(h) and float(np.mean(h)) > 0.5


def new_readings(model_dir, seed):
    cache = Path(model_dir) / f"val_readings_varied_seed{seed}.npz"
    calls = fixed_calls("val", 12, seed=seed, timing="varied")
    if cache.exists() and cache.stat().st_mtime > (Path(model_dir) / "best.pt").stat().st_mtime:
        z = np.load(cache)
        return calls, [z[f"c{i}"] for i in range(len(z.files))]
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_call_model(model_dir, dev)
    probs = []
    for c in calls:
        x, _, _ = load_call(c)
        probs.append(predict(model, x, "stream", dev).astype(np.float32))
    np.savez(cache, **{f"c{i}": p for i, p in enumerate(probs)})
    return calls, probs


def count(calls, probs, people, m):
    """false handoffs, calls, audible distress caught/total, all distress caught/total -- for these people."""
    r = {"false": 0, "calls": 0, "aud_hit": 0, "aud_n": 0, "all_hit": 0, "all_n": 0}
    for c, p in zip(calls, probs):
        if tuple(c["speaker"]) not in people:
            continue
        q = p * np.array([1, 1, m])
        q = q / q.sum(1, keepdims=True)
        t, f = handoff(q), first_distress(c)
        r["calls"] += 1
        if t is not None and (f is None or t < f):
            r["false"] += 1
        elif f is not None:
            r["all_n"] += 1
            r["all_hit"] += int(t is not None)
            if not heard_calm(c):
                r["aud_n"] += 1
                r["aud_hit"] += int(t is not None)
    return r


def main():
    out = {}
    for md in sys.argv[1:]:
        md = Path(md)
        old_calls, old_probs = readings(md, "varied")
        ia, _ = halves(old_calls)
        pa = {tuple(old_calls[i]["speaker"]) for i in ia}
        pb = {tuple(c["speaker"]) for c in old_calls} - pa
        new_calls, new_probs = [], []
        for s in NEW_SEEDS:
            c, p = new_readings(md, s)
            new_calls += c
            new_probs += p
        res = {"halves": []}
        tot = {k: 0 for k in ("false", "calls", "aud_hit", "aud_n", "all_hit", "all_n")}
        for pick, test in ((pa, pb), (pb, pa)):
            ok = []
            for m in LEANS:
                r = count(old_calls, old_probs, pick, m)
                if r["aud_hit"] >= 0.95 * r["aud_n"]:
                    ok.append((r["false"], m))
            m = min(ok)[1] if ok else 1.0
            r = count(new_calls, new_probs, test, m)
            for k in tot:
                tot[k] += r[k]
            res["halves"].append({"m_picked_on_other_half_old_calls": round(float(m), 4), **r,
                                  "false_rate": round(r["false"] / r["calls"], 3),
                                  "audible_caught": round(r["aud_hit"] / max(r["aud_n"], 1), 3),
                                  "all_caught": round(r["all_hit"] / max(r["all_n"], 1), 3)})
        base = count(new_calls, new_probs, pa | pb, 1.0)
        res["held_out_total"] = {**tot, "false_rate": round(tot["false"] / tot["calls"], 3),
                                 "audible_caught": round(tot["aud_hit"] / max(tot["aud_n"], 1), 3),
                                 "all_caught": round(tot["all_hit"] / max(tot["all_n"], 1), 3)}
        res["no_lean_change_same_new_calls"] = {**base, "false_rate": round(base["false"] / base["calls"], 3),
                                                "audible_caught": round(base["aud_hit"] / max(base["aud_n"], 1), 3)}
        curve = []  # same fresh calls, lean picked on them (optimistic): best lean that keeps both halves >= 95%
        for m in LEANS:
            a, b = count(new_calls, new_probs, pa, m), count(new_calls, new_probs, pb, m)
            curve.append((round(float(m), 4), round((a["false"] + b["false"]) / len(new_calls), 3),
                          round(a["aud_hit"] / max(a["aud_n"], 1), 3), round(b["aud_hit"] / max(b["aud_n"], 1), 3)))
        ok = [c for c in curve if min(c[2], c[3]) >= 0.95]
        res["fresh_best_at_95_both_halves(m,false_rate,caught_A,caught_B)"] = min(ok, key=lambda c: c[1]) if ok else None
        res["fresh_curve"] = curve
        out[md.name] = res
        print(md.name, "held out:", res["held_out_total"], "| fresh best at 95%:",
              res["fresh_best_at_95_both_halves(m,false_rate,caught_A,caught_B)"], flush=True)
    OUT.write_text(json.dumps({"note": __doc__.strip().splitlines()[0], "models": out}, indent=1))


if __name__ == "__main__":
    main()
