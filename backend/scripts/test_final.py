"""Fills the gaps for docs/RESULTS.md on test quarters 2-4: single clips with the phone filter on and off,
whole calls both ways (scored per second too), and CPU speed. Nothing is tuned.
    python -I scripts/test_final.py
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import evaluate as ev  # noqa: E402
import torch  # noqa: E402
from compare_side import first_distress, heard_calm  # noqa: E402
from lucent.pipeline import SR, Call, make_cry_addon, make_detector  # noqa: E402
from lucent.tagger import SoundTagger  # noqa: E402
from lucent.testcalls import DATA, test_calls  # noqa: E402

OUT = ROOT / "results"
AV = {r["path"]: (float(r["arousal"]) * 2 - 1, float(r["valence"]) * 2 - 1)
      for r in ev.read(DATA / "feats" / "audeering.csv")}


def clips(det):
    keep = set().union(*(ev.people_in_part(DATA, k) for k in (2, 3, 4)))
    rows = [r for r in ev.read(DATA / "splits.csv") if r["split"] == "test" and r["dataset"] not in ev.SKIP
            and r["state"] in ev.MODEL_STATES and (r["dataset"], r["speaker"]) in keep]
    out = []
    for i, r in enumerate(rows):
        x = ev._load(DATA / r["path"]).astype(np.float32)
        x = np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)])
        row = {k: r.get(k, "") for k in ("path", "dataset", "speaker", "gender", "state")}
        for name, ph in (("on", True), ("off", False)):
            sp = [s for s in Call(det, phone=ph).feed(x) if s["speech"]]
            if sp:
                av = [(s["arousal"], s["valence"]) for s in sp if s["arousal"] is not None]
                row[name] = {"p": det.scaled(np.mean([s["p"] for s in sp], 0)).tolist(),
                             "av": np.mean(av, 0).tolist() if av else None}
        out.append(row)
        if i % 250 == 0:
            print("clip", i, "/", len(rows), flush=True)
    (OUT / "final_clips.json").write_text(json.dumps(out), encoding="utf-8")
    print("clips done", flush=True)


def one_call(det, tagger, cry, c, phone):
    parts = [ev._load(DATA / p) for p, _, _ in c["clips"]]
    ends = np.cumsum([len(x) for x in parts]) / SR       # second at which each clip stops
    wav = np.concatenate(parts).astype(np.float32)
    call, hand, ms, secs = Call(det, tagger, phone=phone, cry=cry), None, [], []
    for s in range(0, len(wav), SR // 2):
        t = time.perf_counter()
        recs = list(call.feed(wav[s:s + SR // 2]))
        if recs:
            ms.append(1000 * (time.perf_counter() - t) / len(recs))
        for r in recs:
            if r["speech"]:           # (true state, guess) for this second of the call
                at = r["t"] - 0.5
                true = next((st for st, a, b in c["segments"] if a <= at < b), c["segments"][-1][0])
                k = min(int(np.searchsorted(ends, at, side="right")), len(parts) - 1)
                ref = AV.get(c["clips"][k][0])               # audEERING's score of the clip playing now
                secs.append((ev.MODEL_STATES.index(true), int(det.scaled(r["p"]).argmax()),
                             r["arousal"], r["valence"], *(ref or (None, None))))
            if hand is None and r.get("latched"):
                hand = r["t"]
    f = first_distress(c)
    return {"speaker": c["speaker"], "handoff_s": hand, "false": hand is not None and (f is None or hand < f),
            "audible": f is not None and not heard_calm(c), "seconds": secs}, ms


def calls(det):
    tagger = SoundTagger(device=det.dev)
    cry = make_cry_addon(det, tagger)
    every = [c for k in (2, 3, 4) for c in test_calls(k, 12, 0)]
    res = {}
    for name, ph in (("off", False), ("on", True)):
        out, ms = [], []
        for i, c in enumerate(every):
            row, m = one_call(det, tagger, cry, c, ph)
            out.append(row)
            ms += m
            if i % 36 == 0:
                print("call", name, i, "/", len(every), flush=True)
        res[name] = {"calls": out, "ms_median": float(np.median(ms)), "ms_p95": float(np.percentile(ms, 95))}
        (OUT / "final_calls.json").write_text(json.dumps(res), encoding="utf-8")
    print("calls done", flush=True)


def cpu():
    det = make_detector("e2v-gru", "calls_e2v_s42", "cpu")
    tagger = SoundTagger(device="cpu")
    cry = make_cry_addon(det, tagger)
    some = test_calls(2, 12, 0)[:3]
    out = {}
    for name, ph in (("off", False), ("on", True)):
        ms = [m for c in some for m in one_call(det, tagger, cry, c, ph)[1]]
        out[name] = {"median": float(np.median(ms)), "p95": float(np.percentile(ms, 95)), "updates": len(ms)}
        print("RESULT cpu", name, out[name], flush=True)
    (OUT / "final_cpu.json").write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    det = make_detector("e2v-gru", "calls_e2v_s42")
    if not (OUT / "final_clips.json").exists():
        clips(det)
    calls(det)
    del det
    torch.cuda.empty_cache()
    cpu()
