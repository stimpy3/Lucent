"""Baseline 1 on the locked test (run after the locked test, 14 Dec): eGeMAPS + logistic regression.

Settings fixed before running, nothing tuned here:
  - training: the same cached eGeMAPS training features as scripts/egemaps_baseline.py (clean + 2 phone copies)
  - C = 0.1, the value that script picked on validation on 8 Dec
  - test: the same clips as results/final_clips.json (test quarters 2-4, BhavVani excluded)
  - two conditions, as for our model: phone filter on (phone_line, as Call(phone=True)) and off (clean)
  - score: UAR over calm / angry / distressed; our model's UAR on the same clips is read from final_clips.json

    python -I scripts/baseline_test.py          # writes results/baseline_test_egemaps.json
"""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from phone_sim import DATA, _load, phone_line  # noqa: E402

STATES = ["calm", "angry", "distressed"]
C = 0.1
_smile = None


def _feats(job):
    global _smile
    import opensmile
    if _smile is None:
        _smile = opensmile.Smile(feature_set=opensmile.FeatureSet.eGeMAPSv02,
                                 feature_level=opensmile.FeatureLevel.Functionals)
    path, cond = job
    try:
        x = _load(DATA / path).astype(np.float32)
        if cond == "on":
            x = phone_line(x)
        if len(x) < 1600:
            return path, cond, None
        return path, cond, _smile.process_signal(x, 16000).iloc[0].to_numpy(np.float32)
    except Exception:  # noqa: BLE001
        return path, cond, None


def uar(pred, gold):
    return float(np.mean([(pred[gold == k] == k).mean() for k in range(len(STATES))]))


def recall(pred, gold):
    return {s: float((pred[gold == i] == i).mean()) for i, s in enumerate(STATES)}


def main(limit=0):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    ours = json.load(open(ROOT / "results" / "final_clips.json", encoding="utf-8"))
    if limit:
        ours = ours[::max(1, len(ours) // limit)][:limit]
    split = {r["path"]: r["split"] for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))}
    Xtr, ytr = [], []
    for r in csv.reader(open(DATA / "feats" / "egemaps.csv", encoding="utf-8")):
        if r[1] in ("clean", "train1", "train2") and split.get(r[0]) == "train":
            Xtr.append(np.array(r[2:], np.float32))
            ytr.append(None)
    # labels for training rows, read once more in the same order
    state = {r["path"]: r["state"] for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))}
    ytr = [STATES.index(state[r[0]]) for r in csv.reader(open(DATA / "feats" / "egemaps.csv", encoding="utf-8"))
           if r[1] in ("clean", "train1", "train2") and split.get(r[0]) == "train"]
    Xtr, ytr = np.nan_to_num(np.stack(Xtr)), np.array(ytr)
    print(f"train {len(ytr)} measurements", flush=True)
    clf = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=3000, class_weight="balanced"))
    clf.fit(Xtr, ytr)

    jobs = [(r["path"], c) for r in ours for c in ("on", "off")]
    feats = {}
    with ProcessPoolExecutor(3) as ex:
        for i, (p, c, x) in enumerate(ex.map(_feats, jobs, chunksize=16)):
            if x is not None:
                feats[(p, c)] = x
            if i % 1000 == 0:
                print(f"  measured {i}/{len(jobs)}", flush=True)

    out = {"label": "run after the locked test (14 Dec); settings fixed before running",
           "baseline": f"eGeMAPSv02 functionals (88) + logistic regression, C={C}, balanced",
           "clips": len(ours)}
    for c in ("on", "off"):
        rows = [r for r in ours if (r["path"], c) in feats and r.get(c)]
        gold = np.array([STATES.index(r["state"]) for r in rows])
        base = clf.predict(np.nan_to_num(np.stack([feats[(r["path"], c)] for r in rows])))
        mine = np.array([int(np.argmax(r[c]["p"])) for r in rows])
        out[f"filter_{c}"] = {"clips_scored": len(rows),
                              "egemaps": {"uar": uar(base, gold), "recall": recall(base, gold)},
                              "ours": {"uar": uar(mine, gold), "recall": recall(mine, gold)}}
        print(f"filter {c}: {len(rows)} clips  eGeMAPS UAR {uar(base, gold):.3f}  ours {uar(mine, gold):.3f}",
              flush=True)
    name = "baseline_test_egemaps_trial.json" if limit else "baseline_test_egemaps.json"
    json.dump(out, open(ROOT / "results" / name, "w"), indent=2)
    print("wrote results/" + name)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
