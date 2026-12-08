"""Cut false handoffs: tune the latch dials on the validation calls only (Day 4, 8 Dec).

The emotion model is NOT changed. Its per-second readings on the 288 validation calls are worked
out once and cached; then only the rules that turn readings into a handoff are varied:

  smooth   average the model's probabilities over the last S seconds (1 = no smoothing)
  unsure   a reading whose top probability is below this is "unsure" -> counts as bad
  dbar     a distressed reading counts as bad only if at least this sure (0 = any)
  rule     N bad readings out of the last M close the latch (2 of 3 today)

Overfitting guard (decided 8 Dec): the 24 validation people are split into halves A and B
(balanced by dataset). Pick on A, check on B, and the reverse; the final pick uses all 24 and
prefers a plateau (neighbouring settings also good). The test set is never loaded.

Pick rule: distress caught >= 95% first, then fewest false handoffs, then shortest delay.

  python -I scripts/tune_latch.py [--model models/calls_gru_init_s42]
Writes docs/report/latch_grid.csv, docs/report/latch_diagnosis.json, docs/report/latch_choice.json
"""
import argparse
import csv
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np  # noqa: E402

REPORT = ROOT / "docs" / "report"
DIST = 2  # index of "distressed" in STATES
GRID = {"smooth": [1, 2, 3, 5], "unsure": [0.35, 0.40, 0.45, 0.50], "dbar": [0.0, 0.6, 0.7, 0.8],
        "rule": [(2, 3), (3, 4), (3, 5)]}
TODAY = {"smooth": 1, "unsure": 0.50, "dbar": 0.0, "rule": (2, 3)}
MIN_CAUGHT = 0.95


def readings(model_dir, timing="fixed"):
    """Per-second probabilities (seconds, 3) for every validation call, cached next to the model."""
    tag = "" if timing == "fixed" else f"_{timing}"
    cache = Path(model_dir) / f"val_readings{tag}.npz"
    calls_cache = Path(model_dir) / f"val_calls{tag}.json"
    fresh = cache.exists() and cache.stat().st_mtime > (Path(model_dir) / "best.pt").stat().st_mtime
    if fresh and calls_cache.exists():
        z = np.load(cache)
        return json.load(open(calls_cache)), [z[f"c{i}"] for i in range(len(z.files))]
    import torch
    from lucent.simcalls import fixed_calls
    from train_calls import load_call_model, predict
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_call_model(model_dir, dev)
    from lucent.simcalls import load_call
    calls = fixed_calls("val", 12, timing=timing)
    probs = []
    for c in calls:
        x, _, _ = load_call(c)
        probs.append(predict(model, x, "stream", dev).astype(np.float32))
    np.savez(cache, **{f"c{i}": p for i, p in enumerate(probs)})
    json.dump(calls, open(calls_cache, "w"))
    return calls, probs


def smooth(p, s):
    if s <= 1:
        return p
    c = np.vstack([np.zeros((1, p.shape[1])), np.cumsum(p, 0)])
    idx = np.arange(1, len(p) + 1)
    lo = np.maximum(idx - s, 0)
    return (c[idx] - c[lo]) / (idx - lo)[:, None]


def bad_flags(p, unsure, dbar):
    conf, top = p.max(1), p.argmax(1)
    is_unsure = conf < unsure
    is_dist = (top == DIST) & (conf >= max(dbar, unsure))
    return is_unsure | is_dist, is_unsure, is_dist


def close_time(bad, n, m):
    """First second (1-based) at which >= n of the last m readings are bad; None if never."""
    c = np.concatenate([[0], np.cumsum(bad)])
    idx = np.arange(1, len(bad) + 1)
    win = c[idx] - c[np.maximum(idx - m, 0)]
    hit = np.nonzero(win >= n)[0]
    return int(hit[0]) + 1 if len(hit) else None


def first_distress(call):
    d = [s for s in call["segments"] if s[0] == "distressed"]
    return d[0][1] if d else None


def evaluate(calls, probs, setting, which=None):
    n, m = setting["rule"]
    false = caught = n_dist = 0
    delays, calm_secs = [], 0.0
    for i, (c, p) in enumerate(zip(calls, probs)):
        if which is not None and i not in which:
            continue
        bad, _, _ = bad_flags(smooth(p, setting["smooth"]), setting["unsure"], setting["dbar"])
        t = close_time(bad, n, m)
        first = first_distress(c)
        calm_secs += (first if first is not None else len(p))
        if t is not None and (first is None or t < first):
            false += 1
        elif first is not None:
            n_dist += 1
            if t is not None:
                caught += 1
                delays.append(t - first)
    total = len(which) if which is not None else len(calls)
    return {"false": false, "false_rate": false / total, "caught": caught / max(n_dist, 1),
            "n_caught": caught, "n_dist": n_dist,
            "delay": float(np.median(delays)) if delays else None,
            "false_per_hour": false / max(calm_secs / 3600, 1e-9), "calls": total}


def diagnose(calls, probs):
    """For today's rules: what tripped each false handoff, and during which true state."""
    from lucent.simcalls import STATES
    cause, during = Counter(), Counter()
    for c, p in zip(calls, probs):
        bad, uns, dis = bad_flags(p, TODAY["unsure"], TODAY["dbar"])
        t = close_time(bad, *TODAY["rule"])
        first = first_distress(c)
        if t is None or (first is not None and t >= first):
            continue
        win = range(max(0, t - TODAY["rule"][1]), t)
        kinds = {"unsure" if uns[k] else "distressed" for k in win if bad[k]}
        cause["only unsure readings" if kinds == {"unsure"} else
              "only distressed readings" if kinds == {"distressed"} else "both"] += 1
        sec = t - 0.5
        seg = next((s for s in c["segments"] if s[1] <= sec < s[2]), c["segments"][-1])
        part = "opening calm" if seg is c["segments"][0] else f"{seg[0]} part"
        during[part] += 1
        # what the model thought in the tripping seconds
    tops = Counter()
    for c, p in zip(calls, probs):
        conf = p.max(1)
        tops["readings"] += len(p)
        tops["unsure (<50%)"] += int((conf < 0.5).sum())
        tops["unsure but top = calm"] += int(((conf < 0.5) & (p.argmax(1) == 0)).sum())
    return {"false_handoffs": sum(cause.values()), "cause": dict(cause), "during": dict(during),
            "readings": dict(tops), "states": list(STATES)}


def halves(calls):
    """Split validation people into A/B, balanced by dataset."""
    spk = sorted({tuple(c["speaker"]) for c in calls})
    a = set()
    for ds in sorted({s[0] for s in spk}):
        a |= set([s for s in spk if s[0] == ds][::2])
    ia = {i for i, c in enumerate(calls) if tuple(c["speaker"]) in a}
    ib = set(range(len(calls))) - ia
    return ia, ib


def settings():
    for s, u, d, r in itertools.product(*GRID.values()):
        yield {"smooth": s, "unsure": u, "dbar": d, "rule": r}


def key(st):
    return (st["smooth"], st["unsure"], st["dbar"], st["rule"])


def neighbours(st):
    out = []
    for k, vals in GRID.items():
        i = vals.index(st[k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                out.append({**st, k: vals[j]})
    return out


def pick(table, robust=False):
    """table: key -> result. Distress caught >= 95% first, then fewest false, then delay."""
    def score(k):
        r = table[k]
        if robust:  # plateau: average over the setting and its neighbours
            st = dict(zip(GRID, k))
            group = [table[key(x)] for x in [st] + neighbours(st)]
            return (min(1, np.mean([g["caught"] for g in group]) >= MIN_CAUGHT) * -1,
                    np.mean([g["false"] for g in group]), r["delay"] or 99)
        return (-(r["caught"] >= MIN_CAUGHT), r["false"], r["delay"] or 99)
    return min(table, key=score)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(ROOT / "models" / "calls_gru_init_s42"))
    ap.add_argument("--timing", default="fixed", choices=["fixed", "varied"], help="which validation calls")
    ap.add_argument("--tag", default="", help="suffix for the output files")
    a = ap.parse_args()
    REPORT.mkdir(parents=True, exist_ok=True)
    calls, probs = readings(a.model, a.timing)
    sfx = a.tag
    print(f"{len(calls)} validation calls, {sum(len(p) for p in probs)} readings")

    diag = diagnose(calls, probs)
    json.dump(diag, open(REPORT / f"latch_diagnosis{sfx}.json", "w"), indent=2)
    print("diagnosis:", json.dumps(diag, indent=1))

    ia, ib = halves(calls)
    full, ta, tb = {}, {}, {}
    rows = []
    for st in settings():
        k = key(st)
        full[k], ta[k], tb[k] = evaluate(calls, probs, st), evaluate(calls, probs, st, ia), evaluate(calls, probs, st, ib)
        rows.append({"smooth_s": st["smooth"], "unsure_below": st["unsure"], "distress_bar": st["dbar"],
                     "rule": f"{st['rule'][0]} of {st['rule'][1]}",
                     **{f"all_{x}": full[k][x] for x in ("false", "caught", "delay", "false_per_hour")},
                     **{f"A_{x}": ta[k][x] for x in ("false", "caught")},
                     **{f"B_{x}": tb[k][x] for x in ("false", "caught")}})
    with open(REPORT / f"latch_grid{sfx}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def show(name, k, res):
        r = res[k]
        print(f"{name:34s} smooth {k[0]}s unsure<{k[1]:.2f} dbar {k[2]:.1f} rule {k[3][0]}/{k[3][1]}: "
              f"false {r['false']}/{r['calls']} caught {r['caught']:.3f} delay {r['delay']}")

    today = key(TODAY)
    show("today (all 24 people)", today, full)
    ka, kb = pick(ta), pick(tb)
    show("picked on A", ka, ta)
    show("  -> checked on B (unseen people)", ka, tb)
    show("picked on B", kb, tb)
    show("  -> checked on A (unseen people)", kb, ta)
    kbest, krob = pick(full), pick(full, robust=True)
    # honest estimate: the same plateau pick made on one half, scored on the other half (people it never saw)
    ra, rb = pick(ta, robust=True), pick(tb, robust=True)
    ha, hb = tb[ra], ta[rb]
    held_out = {"false": ha["false"] + hb["false"], "calls": ha["calls"] + hb["calls"],
                "caught": (ha["n_caught"] + hb["n_caught"]) / max(ha["n_dist"] + hb["n_dist"], 1),
                "picked_on_A": dict(zip(GRID, ra)), "picked_on_B": dict(zip(GRID, rb))}
    print(f"held-out (plateau pick on one half, scored on the other): false {held_out['false']}/{held_out['calls']} "
          f"caught {held_out['caught']:.3f}")
    show("best single (all 24)", kbest, full)
    show("plateau pick (all 24) = CHOICE", krob, full)
    choice = {"setting": dict(zip(GRID, krob)), "result_all": full[krob], "today": full[today], "held_out": held_out,
              "cross_check": {"picked_on_A": {"setting": dict(zip(GRID, ka)), "on_A": ta[ka], "on_B": tb[ka]},
                              "picked_on_B": {"setting": dict(zip(GRID, kb)), "on_B": tb[kb], "on_A": ta[kb]}},
              "neighbours": [{"setting": n, **full[key(n)]} for n in neighbours(dict(zip(GRID, krob)))],
              "model": str(Path(a.model).name), "timing": a.timing, "min_caught": MIN_CAUGHT}
    # safety check across halves: which settings keep distress caught on BOTH halves of the people?
    options = {}
    for th in (0.95, 0.94, 0.90):
        ok = [k for k in full if min(ta[k]["caught"], tb[k]["caught"]) >= th]
        if ok:
            k = min(ok, key=lambda k: (full[k]["false"], full[k]["delay"] or 99))
            options[str(th)] = {"setting": dict(zip(GRID, k)), **full[k],
                                "worst_half_caught": min(ta[k]["caught"], tb[k]["caught"])}
    choice["options_by_worst_half"] = options
    json.dump(choice, open(REPORT / f"latch_choice{sfx}.json", "w"), indent=2, default=list)


if __name__ == "__main__":
    main()
