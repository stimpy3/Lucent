"""Simple baseline (Day 4, 8 Dec): 88 eGeMAPS voice measurements + logistic regression.

A yardstick, not our model. If WavLM + GRU does not clearly beat this, the big model is not
worth it. Same clips, same split, same phone conditions as scripts/train_gru.py:
  train: clean + train1 + train2 copies of every training clip (calm / angry / distressed)
  val:   mobile line, no noise / 20 dB / 10 dB (+ clean), scored with UAR; test never loaded.

eGeMAPS = extended Geneva Minimalistic Acoustic Parameter Set (Eyben et al. 2016): pitch,
loudness, jitter, shimmer, voice quality, spectral shape, pauses; computed with openSMILE.

  python -I scripts/egemaps_baseline.py            # extract (resumable) + train + score
Writes data/feats/egemaps.csv (features, git-ignored) and docs/report/egemaps_results.json.
"""
import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import numpy as np  # noqa: E402

from phone_sim import DATA, _load  # noqa: E402

STATES = ["calm", "angry", "distressed"]
SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan", "omg"}
TRAIN_VERSIONS = ["clean", "train1", "train2"]
VAL_VERSIONS = ["amrnb_clean", "amrnb_20", "amrnb_10", "clean"]
SELECT = ["amrnb_clean", "amrnb_20", "amrnb_10"]
OUT = DATA / "feats" / "egemaps.csv"
REPORT = ROOT / "docs" / "report"
_smile = None


def _feats(job):
    global _smile
    import opensmile
    if _smile is None:
        _smile = opensmile.Smile(feature_set=opensmile.FeatureSet.eGeMAPSv02,
                                 feature_level=opensmile.FeatureLevel.Functionals)
    path, version, src = job
    try:
        x = _load(DATA / src)
        if len(x) < 1600:
            return path, version, None
        return path, version, _smile.process_signal(x, 16000).iloc[0].to_numpy(np.float32).tolist()
    except Exception:  # noqa: BLE001
        return path, version, None


def jobs():
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] not in SKIP and r["state"] in STATES and r["split"] in ("train", "val")]
    phone = {(p["path"], p["copy"]): p["phone_path"]
             for p in csv.DictReader(open(DATA / "phone_copies.csv", encoding="utf-8"))}
    out = []
    for r in rows:
        for v in (TRAIN_VERSIONS if r["split"] == "train" else VAL_VERSIONS):
            src = r["path"] if v == "clean" else phone.get((r["path"], v))
            if src:
                out.append((r["path"], v, src))
    return rows, out


def extract(todo, workers=3):
    done = set()
    if OUT.exists():
        done = {(r[0], r[1]) for r in csv.reader(open(OUT, encoding="utf-8"))}
    todo = [j for j in todo if (j[0], j[1]) not in done]
    print(f"{len(todo)} clips to measure ({len(done)} already done)", flush=True)
    with open(OUT, "a", newline="", encoding="utf-8") as f, ProcessPoolExecutor(workers) as ex:
        w = csv.writer(f)
        for i, (p, v, x) in enumerate(ex.map(_feats, todo, chunksize=32)):
            if x is not None:
                w.writerow([p, v] + [f"{a:.6g}" for a in x])
            if i % 2000 == 0:
                f.flush()
                print(f"  {i}/{len(todo)}", flush=True)


def uar(pred, gold):
    return float(np.mean([(pred[gold == k] == k).mean() for k in range(len(STATES))]))


def main():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    rows, todo = jobs()
    extract(todo)
    label = {r["path"]: (r["split"], STATES.index(r["state"])) for r in rows}
    feats = {}
    for r in csv.reader(open(OUT, encoding="utf-8")):
        feats[(r[0], r[1])] = np.array(r[2:], np.float32)
    Xtr, ytr = [], []
    for (p, v), x in feats.items():
        if label.get(p, ("", 0))[0] == "train":
            Xtr.append(x)
            ytr.append(label[p][1])
    Xtr, ytr = np.nan_to_num(np.stack(Xtr)), np.array(ytr)
    print(f"train {len(ytr)} measurements (3 versions per clip)")
    res = {}
    for C in (0.01, 0.1, 1.0):  # small search, picked on validation (phone mean)
        clf = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=3000, class_weight="balanced"))
        clf.fit(Xtr, ytr)
        r = {}
        for v in VAL_VERSIONS:
            ks = [(p, vv) for (p, vv) in feats if vv == v and label.get(p, ("", 0))[0] == "val"]
            X = np.nan_to_num(np.stack([feats[k] for k in ks]))
            y = np.array([label[k[0]][1] for k in ks])
            pr = clf.predict(X)
            r[v] = {"uar": uar(pr, y), "recall": {s: float((pr[y == i] == i).mean()) for i, s in enumerate(STATES)},
                    "clips": len(y)}
        r["select_uar"] = float(np.mean([r[v]["uar"] for v in SELECT]))
        res[C] = r
        print(f"C={C}: phone mean UAR {r['select_uar']:.3f}  " +
              "  ".join(f"{v} {r[v]['uar']:.3f}" for v in VAL_VERSIONS), flush=True)
    best = max(res, key=lambda c: res[c]["select_uar"])
    REPORT.mkdir(parents=True, exist_ok=True)
    json.dump({"model": "eGeMAPSv02 functionals (88) + logistic regression (balanced)", "best_C": best,
               "val": res[best], "all_C": {str(k): v["select_uar"] for k, v in res.items()}},
              open(REPORT / "egemaps_results.json", "w"), indent=2)
    print(f"best C={best}: phone mean UAR {res[best]['select_uar']:.3f}")


if __name__ == "__main__":
    main()
