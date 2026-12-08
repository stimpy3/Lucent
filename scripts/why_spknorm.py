"""Why didn't speaker normalisation cut false handoffs? Three measurements (validation calls only).

1. Timing: when do false handoffs happen, and how often are calm seconds read as distressed,
   by time into the call? Normalisation is weak early (the caller's own voice counts as much as
   the global average only after k = 200 steps = 20 s), so it can only help late in a call.
2. Did it do its job? Share of feature differences that come from WHO is speaking, in calm
   openings, before vs after normalisation (between-person variance / total variance).
3. Per person: false handoffs for each validation person, v1 vs normalised.

  python -I scripts/why_spknorm.py  ->  docs/report/why_spknorm.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.simcalls import load_call  # noqa: E402
from train_calls import speaker_normalise  # noqa: E402
from tune_latch import bad_flags, close_time, first_distress, readings  # noqa: E402

OLD, NEW = ROOT / "models" / "calls_gru_varied_s42", ROOT / "models" / "calls_gru_spknorm_s42"
OUT = ROOT / "docs" / "report" / "why_spknorm.json"
BINS = [(0, 10), (10, 20), (20, 40), (40, 999)]


def handoff(p):
    return close_time(bad_flags(p, 0.5, 0.0)[0], 2, 3)


def timing(calls, probs):
    when, wrong = defaultdict(int), defaultdict(lambda: [0, 0])
    for c, p in zip(calls, probs):
        t, f = handoff(p), first_distress(c)
        if t is not None and (f is None or t < f):
            when[next(f"{a}-{b}s" for a, b in BINS if a <= t < b)] += 1
        calm_end = min(int(c["segments"][0][2]), len(p))
        for s in range(calm_end):
            k = next(f"{a}-{b}s" for a, b in BINS if a <= s < b)
            wrong[k][0] += int(p[s].argmax() == 2)
            wrong[k][1] += 1
    return {"false_handoffs_by_time": dict(when),
            "calm_seconds_read_distressed_by_time": {k: round(w / n, 4) for k, (w, n) in wrong.items()}}


def person_share(calls, k, gmean, layer_w):
    """Between-person share of variance of the (layer-weighted) features in calm openings."""
    by_spk = defaultdict(lambda: {"raw": [], "norm": []})
    seen = set()
    for c in calls:
        spk = tuple(c["speaker"])
        if (spk, c["story"]) in seen:      # a few calls per person is enough
            continue
        seen.add((spk, c["story"]))
        x, _, _ = load_call(c)
        end = int(c["segments"][0][2] * 10)
        xt = torch.from_numpy(x)[None].float()
        xn = speaker_normalise(xt, gmean, k)[0].numpy()
        w = layer_w[None, :, None]
        for name, arr in (("raw", x), ("norm", xn)):
            v = (arr[:end] * w).sum(1)     # (steps, 768), same layer mix the model uses
            by_spk[spk][name].append(v[::5])
    out = {}
    for name in ("raw", "norm"):
        per = [np.concatenate(d[name]) for d in by_spk.values()]
        allx = np.concatenate(per)
        total = allx.var(0).sum()
        means = np.stack([q.mean(0) for q in per])
        between = (means.var(0) * 1.0).sum()
        out[name] = round(float(between / total), 4)
    return out


def main():
    calls, p_old = readings(OLD, "varied")
    _, p_new = readings(NEW, "varied")
    res = {"v1": timing(calls, p_old), "normalised": timing(calls, p_new)}
    # 2. person share of feature differences, early vs late in the calm opening is implied by k
    cfg = json.load(open(NEW / "config.json"))
    gmean = torch.from_numpy(np.load(NEW / "gmean.npy"))
    sd = torch.load(NEW / "best.pt", map_location="cpu")
    lw = torch.softmax(sd["lw"], 0).numpy()
    res["between_person_share_of_feature_variance"] = person_share(calls, cfg["norm_k"], gmean, lw)
    # 3. per person
    per = defaultdict(lambda: [0, 0])
    for c, a, b in zip(calls, p_old, p_new):
        spk, f = tuple(c["speaker"]), first_distress(c)
        for j, p in enumerate((a, b)):
            t = handoff(p)
            per[spk][j] += int(t is not None and (f is None or t < f))
    rows = sorted(per.items(), key=lambda kv: -kv[1][0])
    res["per_person_v1_vs_normalised"] = [{"person": f"P{i + 1}", "dataset": s[0], "v1": v[0], "normalised": v[1]}
                                          for i, (s, v) in enumerate(rows)]
    res["people_better_same_worse"] = [sum(v[1] < v[0] for v in per.values()), sum(v[1] == v[0] for v in per.values()),
                                       sum(v[1] > v[0] for v in per.values())]
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
