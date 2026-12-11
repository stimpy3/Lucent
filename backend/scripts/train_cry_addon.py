"""Train the crying add-on (docs/HOW_IT_WORKS.md section 14, "crying in calls").

Small neural net (lucent/cry_addon.py new_model; boosted trees until 11 Dec) on
log(tagger 527 scores) + emotion2vec+ pooled features, classes adult / child / none.
The cut on P(adult) is set on training windows only: the 99th percentile of out-of-fold P(adult) on "none"
windows (5 folds grouped by crying recording), so about 1 in 100 no-crying windows goes over it.
On the 350 fresh test calls it handed off 94% of borrower-crying calls (model alone 22%) with no extra
handoffs on calm or baby calls; background adult crying 30%.

  python -I scripts/train_cry_addon.py data/cry_addon/train.npz models/cry_addon
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lucent.cry_addon import features, new_model  # noqa: E402

d = np.load(sys.argv[1])
out = Path(sys.argv[2])
X, y, G = features(d["X"], d["E"]), d["y"], d["G"]

# out-of-fold P(adult) for the cut ("none" windows have no recording: spread them over 50 fake groups)
g2 = np.where(G == "none", np.array([f"none{i % 50}" for i in range(len(G))]), G)
oof = np.zeros(len(y))
for tr, te in GroupKFold(5).split(X, y, g2):
    m = new_model().fit(X[tr], y[tr])
    oof[te] = m.predict_proba(X[te])[:, list(m.classes_).index("adult")]
cut = max(float(np.quantile(oof[y == "none"], 0.99)), 0.5)
print(f"cut {cut:.4f}; adult windows over it (out of fold): {np.mean(oof[y == 'adult'] > cut):.0%}; "
      f"child over it: {np.mean(oof[y == 'child'] > cut):.1%}; none over it: {np.mean(oof[y == 'none'] > cut):.1%}")

model = new_model().fit(X, y)
out.mkdir(parents=True, exist_ok=True)
joblib.dump({"model": model, "cut": cut}, out / "model.joblib")
json.dump({"cut": cut, "classes": list(model.classes_), "n": {c: int((y == c).sum()) for c in model.classes_},
           "train_file": str(sys.argv[1])}, open(out / "info.json", "w"), indent=1)
print("saved", out / "model.joblib")
