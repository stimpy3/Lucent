"""Old model vs the side model on single clips of unheard languages (Basis Gujarati, Punjabi, Telugu).
Same label rule as training (neutral reading = calm; angry; sad/afraid/crying = distressed; calm/happy = calm).
Each clip goes through `Call` as in evaluate.py, phone filter off.      python -I scripts/test_unheard.py
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lucent.metrics import recall_at_false_alarm, uar  # noqa: E402
from lucent.pipeline import SR, Call, make_detector  # noqa: E402
from phone_sim import _load  # noqa: E402

DATA = ROOT / "data"
EMO = {"angry": "angry", "sad": "distressed", "afraid": "distressed", "crying": "distressed", "calm": "calm", "happy": "calm"}
STATES = ["calm", "angry", "distressed"]
LANGS = {"gu-IN": "Gujarati", "pa-IN": "Punjabi", "te-IN": "Telugu"}


def main():
    clips = []
    for loc in LANGS:
        for r in csv.DictReader(open(DATA / "basis" / loc / "labels.csv", encoding="utf-8")):
            state = "calm" if r["intensity"] == "neutral" else EMO.get(r["steer"], "")
            if state:
                clips.append((loc, STATES.index(state), DATA / "basis" / loc / r["path"], r["speaker_id"]))
    out = {}
    for name, model in (("old", "calls_e2v_s42"), ("new", "calls_e2v_side_s42")):
        det = make_detector("e2v-gru", model)
        rows = []
        for i, (loc, gold, path, spk) in enumerate(clips):
            x = _load(path).astype(np.float32)
            x = np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)])
            spoken = [r for r in Call(det, phone=False).feed(x) if r["speech"]]
            if spoken:
                rows.append((loc, gold, det.scaled(np.mean([r["p"] for r in spoken], 0)).tolist(), spk))
            if i % 200 == 0:
                print(name, i, "/", len(clips), flush=True)
        out[name] = rows
    (ROOT / "results" / "unheard_basis.json").write_text(json.dumps(out), encoding="utf-8")
    for loc, title in LANGS.items():
        for name in ("old", "new"):
            v = [r for r in out[name] if r[0] == loc]
            gold = np.array([r[1] for r in v]); p = np.array([r[2] for r in v]); pred = p.argmax(1)
            calm, hot, dis = gold == 0, gold > 0, gold == 2
            rec, _ = recall_at_false_alarm(dis, p[:, 2])
            print(f"RESULT {title:9} {name} clips {len(v)} people {len({r[3] for r in v})} | "
                  f"calm flagged {(pred[calm] != 0).sum()}/{calm.sum()} = {100 * (pred[calm] != 0).mean():.1f}% | "
                  f"angry+distressed flagged {(pred[hot] != 0).sum()}/{hot.sum()} = {100 * (pred[hot] != 0).mean():.1f}% | "
                  f"UAR {uar(gold, pred):.3f} | distress recall@5%FA {rec:.3f}")


if __name__ == "__main__":
    main()
