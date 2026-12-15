"""Prints the numbers in docs/RESULTS.md from the saved runs of test_final.py. Runs no model.
    python -I scripts/final_tables.py
"""
import csv
import glob
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lucent.metrics import ccc, uar  # noqa: E402
from test_text_only import SENTENCE, text_best  # noqa: E402

DATA, OUT = ROOT.parent / "data", ROOT / "results"
STATES = ["calm", "angry", "distressed"]


def read(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


who = {(r["dataset"], r["speaker"]): r for r in read(DATA / "test_parts.csv")}
age = {r["ActorID"]: int(r["Age"]) for r in read(DATA / "crema-d" / "VideoDemographics.csv")}


def lang(c):
    return who[tuple(c["speaker"])]["language"]


def gender(c):
    return who[tuple(c["speaker"])]["gender"]


def age_band(c):
    d, s = c["speaker"]
    if d != "crema-d":
        return None
    return "20-34" if age[s] < 35 else "35-49" if age[s] < 50 else "50+"


def line(name, calls):
    wrong = sum(c["false"] for c in calls)
    aud = [c for c in calls if c["audible"] and not c["false"]]
    got = sum(c["handoff_s"] is not None for c in aud)
    sec = [s for c in calls for s in c["seconds"]]
    gold, pred = np.array([s[0] for s in sec]), np.array([s[1] for s in sec])
    av = [ccc(*zip(*[(s[i], s[i + 2]) for s in sec if s[i] is not None and s[i + 2] is not None])) for i in (2, 3)]
    rec = " ".join(f"{STATES[k][:4]} {(pred[gold == k] == k).mean():.2f}(n={int((gold == k).sum())})" for k in np.unique(gold))
    print(f"  {name:22} ppl {len({tuple(c['speaker']) for c in calls}):2} calls {len(calls):3} | wrong {100 * wrong / len(calls):5.1f}% "
          f"| caught {100 * got / max(len(aud), 1):5.1f}% {got}/{len(aud)} | UAR {uar(gold, pred):.3f} | CCC a {av[0]:.2f} v {av[1]:.2f} | {rec}")


res = json.load(open(OUT / "final_calls.json", encoding="utf-8"))
official = [x for k in (2, 3, 4)
            for x in json.load(open(glob.glob(str(OUT / f"live_calls_test_part{k}_*_s0.json"))[0]))["calls_detail"]]
for filt in ("off", "on"):
    calls = res[filt]["calls"]
    print(f"\n=== calls, filter {filt} | ms median {res[filt]['ms_median']:.0f} p95 {res[filt]['ms_p95']:.0f}")
    seen = [c for c in calls if lang(c) != "Tamil"]
    tamil = [c for c in calls if lang(c) == "Tamil"]
    line("trained", seen)
    line("tamil unheard", tamil)
    for n in ("English", "Hindi", "Bengali", "Marathi"):
        line(n, [c for c in calls if lang(c) == n])
    for grp, part in (("trained", seen), ("tamil", tamil)):
        for g in ("F", "M"):
            line(f"{grp} {g}", [c for c in part if gender(c) == g])
    for b in ("20-34", "35-49", "50+"):
        line(f"age {b}", [c for c in calls if age_band(c) == b])

print("\n=== official locked run (filter off), same groups")
for n, f in (("trained", lambda c: lang(c) != "Tamil"), ("tamil", lambda c: lang(c) == "Tamil")):
    v = [c for c in official if f(c)]
    aud = [c for c in v if c["audible"] and not c["false"]]
    print(f"  {n}: wrong {sum(c['false'] for c in v)}/{len(v)} caught {sum(c['handoff_s'] is not None for c in aud)}/{len(aud)}")
diff = sum((a["false"], a["handoff_s"]) != (b["false"], b["handoff_s"]) for a, b in zip(official, res["off"]["calls"])
           if a["speaker"] == b["speaker"])
print("  same order:", all(a["speaker"] == b["speaker"] for a, b in zip(official, res["off"]["calls"])), "| calls that differ:", diff)

print("\n=== words against voice (clips both filter settings heard)")
clips = [c for c in json.load(open(OUT / "final_clips.json", encoding="utf-8"))
         if c["dataset"] in SENTENCE and "on" in c and "off" in c]
for d in SENTENCE:
    v = [c for c in clips if c["dataset"] == d]
    gold = np.array([STATES.index(c["state"]) for c in v])
    sent = [(d, SENTENCE[d](Path(c["path"]).name)) for c in v]
    voice = [uar(gold, np.array([np.argmax(c[f]["p"]) for c in v])) for f in ("off", "on")]
    print(f"  {d:13} clips {len(v):4} sentences {len(set(sent)):2} | voice off {voice[0]:.3f} on {voice[1]:.3f} | text best {text_best(sent, gold):.3f}")

print("\n=== neutral-only unheard check")
extra = json.load(open(OUT / "unheard_calls_neutral.json", encoding="utf-8"))
print({k: (len(v) if isinstance(v, list) else list(v)[:8]) for k, v in extra.items()} if isinstance(extra, dict) else extra[:2])
