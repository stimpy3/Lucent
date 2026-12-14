"""Range (95% bootstrap interval) for false handoffs and distress caught, from a saved live-calls result.

Whole people are resampled, not single calls: one person's calls are alike, so resampling calls would
make the range look narrower than it really is. The range only covers wobble from having few people;
it says nothing about kinds of people or languages that are not in the data.
  python -I scripts/bootstrap_ci.py results/live_calls_e2v-gru_s0.json [--m 0.4] [--quarter] [--n 2000]
  --m: re-score each call at this m from its saved per-second readings (CallGuard replay, as in
       rescore_live_calls.py) instead of using the handoffs saved by the live run.
  --quarter: also split the people into 4 fixed groups (seed 0) and show each quarter's range alone,
             to see how much a quarter-sized first look can tell.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))


def rates(rows):
    false = np.mean([r["false"] for r in rows])
    aud = [r for r in rows if r["audible"] and not r["false"]]
    caught = np.mean([r["handoff_s"] is not None for r in aud]) if aud else np.nan
    return false, caught


def boot(rows, n, rng):
    people = sorted({r["speaker"] for r in rows})
    by = {p: [r for r in rows if r["speaker"] == p] for p in people}
    out = []
    for _ in range(n):
        pick = rng.choice(people, size=len(people), replace=True)
        out.append(rates([r for p in pick for r in by[p]]))
    out = np.array(out, dtype=float)
    lo, hi = np.nanpercentile(out, [2.5, 97.5], axis=0)
    point = rates(rows)
    return {"people": len(people), "calls": len(rows),
            "false_rate": [round(point[0], 3), round(lo[0], 3), round(hi[0], 3)],
            "caught": [round(point[1], 3), round(lo[1], 3), round(hi[1], 3)]}


def show(name, b):
    f, c = b["false_rate"], b["caught"]
    print(f"{name:12s} {b['people']:3d} people {b['calls']:4d} calls | false handoffs {f[0]:.1%} "
          f"({f[1]:.1%}-{f[2]:.1%}) | distress caught {c[0]:.1%} ({c[1]:.1%}-{c[2]:.1%})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("result")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--quarter", action="store_true")
    ap.add_argument("--m", type=float, help="re-score at this m from the saved readings")
    a = ap.parse_args()
    rows = json.loads(Path(a.result).read_text())["calls_detail"]
    for r in rows:   # speaker is saved as [dataset, person id]
        r["speaker"] = "/".join(map(str, r["speaker"])) if isinstance(r["speaker"], list) else r["speaker"]
    if a.m is not None:
        from rescore_live_calls import handoff_at
        for r in rows:
            r["handoff_s"] = handoff_at(r["p"], a.m)
            f = r["distress_from_s"]
            r["false"] = r["handoff_s"] is not None and (f is None or r["handoff_s"] < f)
    rng = np.random.default_rng(0)
    res = {"all": boot(rows, a.n, rng)}
    show("all", res["all"])
    if a.quarter:
        people = sorted({r["speaker"] for r in rows})
        order = np.random.default_rng(0).permutation(people)
        for q in range(4):
            grp = set(order[q::4])
            res[f"quarter_{q + 1}"] = boot([r for r in rows if r["speaker"] in grp], a.n, rng)
            show(f"quarter {q + 1}", res[f"quarter_{q + 1}"])
    out = Path(a.result).with_name(Path(a.result).stem + (f"_m{a.m}" if a.m is not None else "") + "_bootstrap.json")
    out.write_text(json.dumps(res, indent=1))
    print("saved", out)


if __name__ == "__main__":
    main()
