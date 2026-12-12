"""Voice model against the best possible text-only model on the same matched-text test clips.

Matched-text sets have every person say the same sentences in different emotions, so all a text-only model
can use is WHICH sentence was said. Its best possible UAR is found directly: for each sentence, answer the
state that helps UAR most, chosen on these very clips (favouring the text side). No transcripts needed.
Test quarters 2-4, scored as in evaluate.py. Nothing is tuned.      python -I scripts/test_text_only.py
"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import evaluate as ev  # noqa: E402
from lucent.metrics import uar  # noqa: E402

DATA = ev.ROOT / "data"
SENTENCE = {                      # sentence id from the file name
    "crema-d": lambda n: n.split("_")[1],
    "ravdess": lambda n: n.split("-")[4],
    "subesco": lambda n: re.search(r"_S_(\d+)_", n).group(1),
    "maserc": lambda n: "1",
    "hindi_kaggle": lambda n: re.search(r"-(\d+)\.wav$", n).group(1),
    "emota": lambda n: n.split("_")[1],
}


def text_best(sent, gold):
    """Highest UAR any answer-per-sentence rule can reach on these clips."""
    total = np.bincount(gold, minlength=3)
    pred = np.empty_like(gold)
    for s in set(sent):
        at = np.array([x == s for x in sent])
        share = np.bincount(gold[at], minlength=3) / np.maximum(total, 1)
        pred[at] = share.argmax()
    return uar(gold, pred)


def main():
    keep = set().union(*(ev.people_in_part(DATA, k) for k in (2, 3, 4)))
    rows = [r for r in ev.read(DATA / "splits.csv") if r["split"] == "test" and r["dataset"] in SENTENCE
            and r["state"] in ev.MODEL_STATES and (r["dataset"], r["speaker"]) in keep]
    det = ev.make_detector("e2v-gru", "calls_e2v_s42")
    out = []
    for i, r in enumerate(rows):
        got = ev.run_clip(det, ev._load(DATA / r["path"]).astype(np.float32))
        if got:
            out.append({"dataset": r["dataset"], "sentence": SENTENCE[r["dataset"]](Path(r["path"]).name),
                        "gold": ev.MODEL_STATES.index(r["state"]), "p": got[0].tolist()})
        if i % 250 == 0:
            print("clip", i, "/", len(rows), flush=True)
    res = {}
    for d in [*SENTENCE, "all"]:
        v = [x for x in out if d in ("all", x["dataset"])]
        if not v:
            continue
        gold = np.array([x["gold"] for x in v])
        sent = [(x["dataset"], x["sentence"]) for x in v]
        res[d] = {"clips": len(v), "sentences": len(set(sent)),
                  "voice_uar": round(float(uar(gold, np.array([np.argmax(x["p"]) for x in v]))), 3),
                  "text_best_uar": round(float(text_best(sent, gold)), 3)}
        print("RESULT", d, res[d])
    (ROOT / "results" / "text_only_matched.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
