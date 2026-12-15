"""Baseline 2 on the locked test (run after the locked test, 14 Dec): emotion2vec+ large as downloaded.

Settings fixed before running, nothing tuned here:
  - the downloaded model replaces our model (engine "e2v-large"): no training, no memory, m = 1
  - everything else stays as in scripts/test_final.py: same test clips (quarters 2-4), same test calls,
    same latch and sound tagger; the crying add-on only if it builds for this engine (it is printed)
  - phone filter on and off; our model's numbers are already in final_clips.json / final_calls.json

    python -I scripts/baseline_test_e2v.py [n]     # n > 0: trial on n clips and 3 calls
Writes results/baseline_test_e2v_clips.json and results/baseline_test_e2v_calls.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import evaluate as ev  # noqa: E402
import test_final as tf  # noqa: E402
from lucent.pipeline import SR, Call, make_cry_addon, make_detector  # noqa: E402
from lucent.tagger import SoundTagger  # noqa: E402
from lucent.testcalls import test_calls  # noqa: E402

OUT = ROOT / "results"


def clips(det, limit):
    ours = json.load(open(OUT / "final_clips.json", encoding="utf-8"))   # the same clips our model was scored on
    if limit:
        ours = ours[::max(1, len(ours) // limit)][:limit]
    out = []
    for i, r in enumerate(ours):
        x = ev._load(ev.DATA / r["path"]).astype(np.float32) if hasattr(ev, "DATA") else None
        if x is None:
            x = ev._load(tf.DATA / r["path"]).astype(np.float32)
        x = np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)])
        row = {k: r[k] for k in ("path", "dataset", "speaker", "gender", "state")}
        for name, ph in (("on", True), ("off", False)):
            sp = [s for s in Call(det, phone=ph).feed(x) if s["speech"]]
            if sp:
                row[name] = {"p": det.scaled(np.mean([s["p"] for s in sp], 0)).tolist()}
        out.append(row)
        if i % 250 == 0:
            print("clip", i, "/", len(ours), flush=True)
    name = "baseline_test_e2v_clips" + ("_trial" if limit else "") + ".json"
    (OUT / name).write_text(json.dumps(out), encoding="utf-8")
    states = ["calm", "angry", "distressed"]
    for c in ("on", "off"):
        rows = [r for r in out if r.get(c)]
        gold = np.array([states.index(r["state"]) for r in rows])
        base = np.array([int(np.argmax(r[c]["p"])) for r in rows])
        mine = {r["path"]: int(np.argmax(r[c]["p"])) for r in ours if r.get(c)}
        mine = np.array([mine.get(r["path"], -1) for r in rows])
        u = lambda p: float(np.mean([(p[gold == k] == k).mean() for k in range(3)]))  # noqa: E731
        print(f"RESULT clips filter {c}: {len(rows)} clips  emotion2vec+ UAR {u(base):.3f}  ours {u(mine):.3f}",
              flush=True)


def calls(det, limit):
    import ckpt
    tagger = SoundTagger(device=det.dev)
    try:
        cry = make_cry_addon(det, tagger)
        print("crying add-on:", "on" if cry else "off", flush=True)
    except Exception as e:  # noqa: BLE001
        cry = None
        print("crying add-on: off (", e, ")", flush=True)
    every = [c for k in (2, 3, 4) for c in test_calls(k, 12, 0)]
    if limit:
        every = every[:3]
    res = {"label": "run after the locked test (14 Dec)", "engine": det.name, "crying_addon": cry is not None}
    name = "baseline_test_e2v_calls" + ("_trial" if limit else "") + ".json"
    for ph_name, ph in (("off", False),):  # clean audio only (14 Dec: the headline figure is clean audio)
        ck = f"e2v_calls_{ph_name}" + ("_trial" if limit else "")
        st = ckpt.load(ck, {"out": [], "ms": []})
        out, ms = st["out"], st["ms"]
        for i, c in enumerate(every):
            if i < len(out):
                continue
            row, m = tf.one_call(det, tagger, cry, c, ph)
            out.append(row)
            ms += m
            if len(out) % 10 == 0 or len(out) == len(every):
                ckpt.save(ck, {"out": out, "ms": ms})
            if i % 36 == 0:
                print("call", ph_name, i, "/", len(every), flush=True)
        res[ph_name] = {"calls": out, "ms_median": float(np.median(ms))}
        (OUT / name).write_text(json.dumps(res), encoding="utf-8")
        aud = [c for c in out if c["audible"]]
        caught = sum(c["handoff_s"] is not None and not c["false"] for c in aud)
        false = sum(c["false"] for c in out)
        print(f"RESULT calls filter {ph_name}: {len(out)} calls, caught {caught}/{len(aud)} audible distress, "
              f"wrong handoffs {false}/{len(out)}", flush=True)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    det = make_detector("e2v-large")
    clips(det, n)
    calls(det, n)
