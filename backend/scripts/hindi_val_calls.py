"""All 4 Hindi speakers never trained on, whole calls, 14 Dec: k4, k7 (locked test), k3, k5 (also used to pick settings).
Same frozen setup as the locked test: e2v-gru calls_e2v_s42, m 0.4, filter off, tagger + crying add-on.
    python -I scripts/hindi_val_calls.py       # writes results/hindi_4_speakers.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import ckpt  # noqa: E402
import test_final as tf  # noqa: E402
from lucent.pipeline import make_cry_addon, make_detector  # noqa: E402
from lucent.tagger import SoundTagger  # noqa: E402
from lucent.metrics import uar  # noqa: E402
from lucent.testcalls import calls_from_audio, test_calls  # noqa: E402

det = make_detector("e2v-gru", "calls_e2v_s42")
tagger = SoundTagger(device=det.dev)
cry = make_cry_addon(det, tagger)
calls = calls_from_audio("val", {("hindi_kaggle", "k3"), ("hindi_kaggle", "k5")}, 12, 0)
calls += [c for c in test_calls(1, 12, 0) if c["speaker"] == ["hindi_kaggle", "k7"]]     # quarter 1, same calls as then
k4 = json.load(open(ROOT / "results" / "final_calls.json", encoding="utf-8"))
res = {}
for name, ph in (("off", False), ("on", True)):
    out = ckpt.load(f"hindi_{name}", [])
    for c in calls[len(out):]:
        out.append(tf.one_call(det, tagger, cry, c, ph)[0])
        ckpt.save(f"hindi_{name}", out)
    out += [c for c in k4[name]["calls"] if c["speaker"] == ["hindi_kaggle", "k4"]]
    sec = [x for c in out for x in c["seconds"]]
    gold, pred = np.array([x[0] for x in sec]), np.array([x[1] for x in sec])
    aud = [c for c in out if c["audible"] and not c["false"]]
    res[name] = {"people": len({c["speaker"][1] for c in out}), "calls": len(out), "uar": uar(gold, pred),
                 "wrong": sum(c["false"] for c in out), "caught": sum(c["handoff_s"] is not None for c in aud),
                 "audible": len(aud)}
    print("RESULT", name, res[name], flush=True)
json.dump(res, open(ROOT / "results" / "hindi_4_speakers.json", "w"), indent=2)
