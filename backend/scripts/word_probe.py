"""Word probe (14 Dec). Settings fixed before running, nothing tuned:

Question: does our model carry WHICH sentence was said, not only HOW it was said?
  - clips: CREMA-D (12 fixed sentences, each said by every actor in 6 emotions), clean audio
  - readings: (a) emotion2vec+ features going into our model, averaged over time (3 layers, mixed with the
    model's own layer weights); (b) our GRU's hidden state averaged over the clip, just before its outputs
  - probe: logistic regression, trained on training-split actors, scored on validation actors (test features were never extracted)
  - score: share of validation clips whose sentence the probe names (chance = 1 in 12 = 8.3%);
    the same probe predicting the emotion state is printed beside it as a contrast
Low sentence accuracy in (b) = our model keeps little word information.

    python -I scripts/word_probe.py          # writes results/word_probe.json
"""
import csv
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("LUCENT_FEATS", "e2v_large")
import numpy as np  # noqa: E402
import torch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from train_calls import load_call_model  # noqa: E402

DATA = ROOT.parent / "data"
STATES = ["calm", "angry", "distressed"]


def readings(model, x, dev):
    x = torch.from_numpy(x.astype(np.float32))[None].to(dev)          # (1, t, 3, 1024)
    mixed = (x * torch.softmax(model.lw, 0)[None, None, :, None]).sum(2)
    h, _ = model.rnn(model.inp(mixed))
    return mixed[0].mean(0).cpu().numpy(), h[0].mean(0).cpu().numpy()


def main():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = load_call_model(ROOT.parent / "models" / "calls_e2v_s42", dev).eval()
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] == "crema-d" and r["split"] in ("train", "val") and r["state"] in STATES]
    data = {"train": ([], [], [], []), "val": ([], [], [], [])}
    with torch.no_grad():
        for r in rows:
            f = DATA / "feats" / "e2v_large" / "clean" / Path(r["path"]).with_suffix(".npy")
            if not f.exists():
                continue
            a, b = readings(model, np.load(f), dev)
            d = data[r["split"]]
            d[0].append(a), d[1].append(b), d[2].append(Path(r["path"]).name.split("_")[1]), d[3].append(r["state"])
    out = {"label": "14 Dec, validation actors (test features were never extracted)", "chance_sentence": 1 / 12,
           "train_clips": len(data["train"][0]), "test_clips": len(data["val"][0])}
    for i, name in ((0, "emotion2vec+ features (input)"), (1, "our GRU (inside the model)")):
        for j, target in ((2, "sentence"), (3, "state")):
            clf = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000))
            clf.fit(np.stack(data["train"][i]), data["train"][j])
            acc = float((clf.predict(np.stack(data["val"][i])) == np.array(data["val"][j])).mean())
            out[f"{name} -> {target}"] = acc
            print(f"RESULT {name:32} predicts {target:8}: {100 * acc:.1f}% of validation clips", flush=True)
    json.dump(out, open(ROOT / "results" / "word_probe.json", "w"), indent=2)


if __name__ == "__main__":
    main()
