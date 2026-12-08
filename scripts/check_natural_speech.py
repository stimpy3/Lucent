"""Cause check C3: does v1 read ordinary natural speech (OMG-Emotion YouTube clips, validation split,
no acted emotion) as distressed? Compares the share of seconds read distressed on OMG clips, split by
OMG's human majority emotion vote, with acted calm clips. Clip read on its own (stream mode, fresh memory).
  python -I scripts/check_natural_speech.py [model dir]  ->  docs/report/natural_speech[_<model>].json
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.simcalls import feat_path  # noqa: E402
from train_calls import load_call_model, predict  # noqa: E402

OUT = ROOT / "docs" / "report" / "natural_speech.json"  # per model: natural_speech_<model>.json if a model is given


def main():
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    md = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "models" / "calls_gru_varied_s42"
    model = load_call_model(md, dev)
    names = {"0": "anger", "1": "disgust", "2": "fear", "3": "happy", "4": "neutral", "5": "sad", "6": "surprise"}
    vote = {}  # (video, utterance) -> human majority emotion (OMG's own annotators, they saw the video)
    for f in ["omg_TrainVideos.csv", "omg_ValidationVideos.csv", "omg_TestVideos_WithLabels.csv"]:
        for r in csv.DictReader(open(ROOT / "data" / "omg-emotion" / f, encoding="utf-8")):
            vote[(r["video"], Path(r["utterance"]).stem)] = names.get(r["EmotionMaxVote"], "?")
    rows = [r for r in csv.DictReader(open(ROOT / "data" / "splits.csv", encoding="utf-8")) if r["split"] == "val"
            and (r["dataset"] == "omg" or r["state"] == "calm")]
    groups = defaultdict(list)
    for r in rows:
        f = feat_path("clean", r["path"])
        if not Path(f).exists():
            continue
        x = np.load(f).astype(np.float32)
        if len(x) < 10:
            continue
        with torch.no_grad():
            p = predict(model, x, "stream", dev)
        share = float((p.argmax(1) == 2).mean())
        if r["dataset"] == "omg":
            pp = Path(r["path"])
            g = "natural (OMG), people voted: " + vote.get((pp.parent.name, pp.stem), "unknown")
        else:
            g = f"acted calm: {r['dataset']}"
        groups[g].append(share)
    out = {g: {"clips": len(v), "share_of_seconds_read_distressed": round(float(np.mean(v)), 3),
               "clips_mostly_read_distressed": round(float(np.mean(np.array(v) > 0.5)), 3)}
           for g, v in sorted(groups.items())}
    (OUT if len(sys.argv) == 1 else OUT.with_name(f"natural_speech_{md.name}.json")).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
