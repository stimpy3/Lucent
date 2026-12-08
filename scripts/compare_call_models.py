"""Score call models side by side on the varied-timing validation calls (test set never loaded).

For each model, with the current handoff rule (unsure < 50%, any distressed, 2 of 3):
  - false handoffs (of 288), distress caught, caught on each half of the people (A/B), median delay
  - "starts distressed" calls: distress from the very first second (fresh model memory)
  - per dataset/language and per gender: false-handoff rate, calm seconds read as distressed
  - share of false handoffs from the 3 worst people

  python -I scripts/compare_call_models.py models/calls_gru_varied_s42 models/calls_gru_spknorm_s42
  -> docs/report/compare_call_models.json
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from tune_latch import bad_flags, close_time, first_distress, halves, readings  # noqa: E402

OUT = ROOT / "docs" / "report" / "compare_call_models.json"
RULE = (0.5, 0.0, 2, 3)


def handoff(p):
    return close_time(bad_flags(p, RULE[0], RULE[1])[0], RULE[2], RULE[3])


def starts_distressed(model_dir, calls):
    import torch
    from lucent.simcalls import load_call
    from train_calls import load_call_model, predict
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_call_model(model_dir, dev)
    hit = n = 0
    delays = []
    for c in calls:
        f = first_distress(c)
        if f is None:
            continue
        x, _, _ = load_call(c)
        t = handoff(predict(model, x[int(round(f * 10)):], "stream", dev))
        n += 1
        if t is not None:
            hit += 1
            delays.append(t)
    return {"calls": n, "caught": hit, "caught_rate": round(hit / n, 4),
            "median_seconds_to_handoff": float(np.median(delays)) if delays else None}


def score(model_dir):
    calls, probs = readings(model_dir, "varied")
    gender = {(r["dataset"], r["speaker"]): r["gender"] or "unknown"
              for r in csv.DictReader(open(ROOT / "data" / "splits.csv", encoding="utf-8"))}
    ia, ib = halves(calls)
    false = caught = n_dist = 0
    delays, per_person = [], Counter()
    grp = defaultdict(lambda: {"calls": 0, "false": 0, "dist": 0, "caught": 0, "calm_s": 0, "calm_wrong": 0})
    half = {"A": [0, 0], "B": [0, 0]}
    for i, (c, p) in enumerate(zip(calls, probs)):
        spk = tuple(c["speaker"])
        t, f = handoff(p), first_distress(c)
        is_false = t is not None and (f is None or t < f)
        calm_end = int(c["segments"][0][2])
        wrong = int((p[:calm_end].argmax(1) == 2).sum())
        for g in (f"dataset:{spk[0]}", f"gender:{gender.get(spk, 'unknown')}"):
            grp[g]["calls"] += 1
            grp[g]["false"] += int(is_false)
            grp[g]["calm_s"] += min(calm_end, len(p))
            grp[g]["calm_wrong"] += wrong
        if is_false:
            false += 1
            per_person[spk] += 1
        elif f is not None:
            n_dist += 1
            h = "A" if i in ia else "B"
            half[h][1] += 1
            for g in (f"dataset:{spk[0]}", f"gender:{gender.get(spk, 'unknown')}"):
                grp[g]["dist"] += 1
            if t is not None:
                caught += 1
                half[h][0] += 1
                delays.append(t - f)
                for g in (f"dataset:{spk[0]}", f"gender:{gender.get(spk, 'unknown')}"):
                    grp[g]["caught"] += 1
    top3 = sum(v for _, v in per_person.most_common(3))
    groups = {g: {"calls": v["calls"], "false_rate": round(v["false"] / v["calls"], 3),
                  "caught_rate": round(v["caught"] / v["dist"], 3) if v["dist"] else None,
                  "calm_seconds_read_distressed": round(v["calm_wrong"] / max(v["calm_s"], 1), 3)}
              for g, v in sorted(grp.items())}
    return {"false": false, "calls": len(calls), "caught": caught, "distress_calls": n_dist,
            "caught_rate": round(caught / max(n_dist, 1), 4),
            "caught_half_A": round(half["A"][0] / max(half["A"][1], 1), 4),
            "caught_half_B": round(half["B"][0] / max(half["B"][1], 1), 4),
            "median_delay_s": float(np.median(delays)) if delays else None,
            "false_from_worst_3_people": top3, "people_with_no_false": sum(1 for s in {tuple(c["speaker"]) for c in calls} if per_person[s] == 0),
            "starts_distressed": starts_distressed(model_dir, calls), "groups": groups}


def main():
    res = {Path(m).name: score(Path(m)) for m in sys.argv[1:]}
    OUT.write_text(json.dumps({"rule": "unsure < 50%, any distressed, 2 of 3", "models": res}, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
