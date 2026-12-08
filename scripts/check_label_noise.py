"""Cause check A1: are the 'calm' clips the model reads as distressed ones that human listeners ALSO
hear as sad/fearful? (label noise in acted data). Uses CREMA-D's own crowd votes (voice-only majority,
data/crema-d/processedResults/summaryTable.csv; 2,443 raters in the original study).

1. Training data: share of clips labelled calm (neutral/happy) whose voice-only majority vote is sad
   or fear (= our 'distressed'), and the reverse.
2. Validation: model's average 'distressed' reading on calm clips (from the practice calls), split by
   what listeners heard.
  python -I scripts/check_label_noise.py  ->  docs/report/label_noise.json
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.simcalls import feat_path  # noqa: E402
from tune_latch import readings  # noqa: E402

OUT = ROOT / "docs" / "report" / "label_noise.json"
HEARD = {"N": "calm", "H": "calm", "A": "angry", "S": "distressed", "F": "distressed", "D": "other"}


def heard(vote):
    """Voice-only majority vote -> our state; ties like 'N:S' -> 'tie'."""
    return HEARD.get(vote, "tie") if ":" not in vote else "tie"


def main():
    votes = {r["FileName"]: r["VoiceVote"] for r in
             csv.DictReader(open(ROOT / "data" / "crema-d" / "processedResults" / "summaryTable.csv", encoding="utf-8"))}
    rows = [r for r in csv.DictReader(open(ROOT / "data" / "splits.csv", encoding="utf-8"))
            if r["dataset"] == "crema-d" and r["state"] in ("calm", "angry", "distressed")]
    table = defaultdict(lambda: defaultdict(int))
    for r in rows:
        if r["split"] == "train":
            table[r["state"]][heard(votes.get(Path(r["path"]).stem, "?"))] += 1
    train = {lab: {h: round(n / sum(d.values()), 3) for h, n in sorted(d.items())} | {"clips": sum(d.values())}
             for lab, d in table.items()}

    calls, probs = readings(ROOT / "models" / "calls_gru_varied_s42", "varied")
    score = defaultdict(list)
    for c, p in zip(calls, probs):
        ends, t = [], 0
        for path, state, v in c["clips"]:
            t += np.load(feat_path(v, path), mmap_mode="r").shape[0]
            ends.append(t)
        for s in range(len(p)):
            k = int(np.searchsorted(ends, 10 * s + 9, side="right"))
            if k < len(c["clips"]) and c["clips"][k][1] == "calm" and c["clips"][k][0].startswith("crema-d/"):
                score[c["clips"][k][0]].append(float(p[s, 2]))
    by_heard = defaultdict(list)
    for path, v in score.items():
        by_heard[heard(votes.get(Path(path).stem, "?"))].append(np.mean(v))
    val = {h: {"clips": len(v), "mean_distressed_reading": round(float(np.mean(v)), 3),
               "share_read_distressed_over_50pct": round(float(np.mean(np.array(v) > 0.5)), 3)}
           for h, v in sorted(by_heard.items())}
    misread = [p for p, v in score.items() if np.mean(v) > 0.5]
    mis_heard = defaultdict(int)
    for p in misread:
        mis_heard[heard(votes.get(Path(p).stem, "?"))] += 1
    out = {"training_labels_vs_what_listeners_heard (CREMA-D, voice only)": train,
           "validation_calm_clips_by_what_listeners_heard": val,
           "misread_calm_clips (>50% distressed) by what listeners heard": dict(mis_heard),
           "misread_total": len(misread)}
    OUT.write_text(json.dumps(out, indent=1))
    # Clips for the retrain test: CREMA-D training clips labelled distressed that listeners heard as calm.
    noisy = [r["path"] for r in rows if r["split"] == "train" and r["state"] == "distressed"
             and heard(votes.get(Path(r["path"]).stem, "?")) == "calm"]
    (ROOT / "data" / "exclude_heard_calm.txt").write_text("\n".join(noisy), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
