"""Old model vs the side model (Tamil added) on the same live-pipeline calls, people neither trained on.
  Kannada       : 6 people, unheard language (both models run)
  Seen languages: locked-test quarters 2-4 calls (old results reused; side model run on the same calls)
  Tamil         : EmoTa people of quarters 3 and 4 only (held out of the side model's training)
Settings identical for both: m = 0.4, phone filter off, crying add-on on. The test set was already used,
so this is a side experiment, not a new clean test.   python -I scripts/compare_side.py
"""
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import torch  # noqa: E402
from lucent.pipeline import SR, Call, make_cry_addon, make_detector  # noqa: E402
from lucent.tagger import SoundTagger  # noqa: E402
from lucent.testcalls import DATA, calls_from_audio, test_calls  # noqa: E402
from phone_sim import _load  # noqa: E402
from tune_latch import first_distress  # noqa: E402
import csv  # noqa: E402

lang = {(x["dataset"], x["speaker"]): x["language"] for x in csv.DictReader(open(DATA / "test_parts.csv", encoding="utf-8"))}
part = {(x["dataset"], x["speaker"]): x["part"] for x in csv.DictReader(open(DATA / "test_parts.csv", encoding="utf-8"))}
CREMA = {r["FileName"]: r["VoiceVote"] for r in
         csv.DictReader(open(DATA / "crema-d" / "processedResults" / "summaryTable.csv", encoding="utf-8"))}


def heard_calm(c):      # as run_live_calls.py
    h = [CREMA.get(Path(p).stem, "?") in ("N", "H") for p, st, _ in c["clips"]
         if st == "distressed" and p.startswith("crema-d/")]
    return bool(h) and float(np.mean(h)) > 0.5


def run(det, tagger, cry, calls, label):
    rows = []
    for i, c in enumerate(calls):
        wav = np.concatenate([_load(DATA / p) for p, _, _ in c["clips"]]).astype(np.float32)
        call, hand, reason = Call(det, tagger, phone=False, cry=cry), None, None
        for s in range(0, len(wav), SR // 2):
            for r in call.feed(wav[s:s + SR // 2]):
                if hand is None and r.get("latched"):
                    hand, reason = r["t"], r.get("reason")
        f = first_distress(c)
        rows.append({"speaker": c["speaker"], "handoff_s": hand, "false": hand is not None and (f is None or hand < f),
                     "audible": f is not None and not heard_calm(c), "reason": reason})
        if i % 36 == 0:
            print(f"{label} {i}/{len(calls)}", flush=True)
    return rows


def line(name, rows):
    fa = sum(x["false"] for x in rows)
    aud = [x for x in rows if x["audible"] and not x["false"]]
    c = sum(x["handoff_s"] is not None for x in aud)
    print(f"  {name:34} wrong {fa:3}/{len(rows):3} = {100 * fa / len(rows):5.1f}% | caught {c:3}/{len(aud):3} = {100 * c / max(len(aud), 1):5.1f}%")


def main():
    old = [x for k in (2, 3, 4) for x in json.load(open(glob.glob(str(ROOT / f"results/live_calls_test_part{k}_*_s0.json"))[0]))["calls_detail"]]
    calls = [c for k in (2, 3, 4) for c in test_calls(k, 12, 0)]
    seen = [c for c in calls if lang[tuple(c["speaker"])] != "Tamil"]
    tamil = [c for c in calls if c["speaker"][0] == "emota" and part[tuple(c["speaker"])] in "34"]
    os.environ["LUCENT_SPLITS"] = "splits_side.csv"
    kan = calls_from_audio("side_test", None, 12, 0)
    del os.environ["LUCENT_SPLITS"]
    out = {}
    for name, model, sets in (("old", "calls_e2v_s42", {"kannada": kan}),
                              ("new", "calls_e2v_side_s42", {"kannada": kan, "seen": seen, "tamil": tamil})):
        det = make_detector("e2v-gru", model)
        tagger = SoundTagger(device=det.dev)
        cry = make_cry_addon(det, tagger)
        for k, v in sets.items():
            out[f"{name}_{k}"] = run(det, tagger, cry, v, f"{name} {k}")
        del det, tagger, cry
        torch.cuda.empty_cache()
    out["old_seen"] = [x for x in old if lang[tuple(x["speaker"])] != "Tamil"]
    out["old_tamil"] = [x for x in old if x["speaker"][0] == "emota" and part[tuple(x["speaker"])] in "34"]
    (ROOT / "results" / "compare_side.json").write_text(json.dumps(out), encoding="utf-8")
    for k, title in (("seen", "Seen languages (quarters 2-4)"), ("tamil", "Tamil unheard (EmoTa q3+q4)"), ("kannada", "Kannada (unheard language)")):
        print(title)
        line("old model", out[f"old_{k}"])
        line("new model (Tamil added)", out[f"new_{k}"])


if __name__ == "__main__":
    main()
