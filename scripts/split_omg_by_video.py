"""Re-split OMG-Emotion clips so no YouTube video appears in two splits.

OMG's official train/val/test share YouTube videos (same speaker in train and
test), so they are not speaker-independent. This groups every clip by its
YouTube link and splits links 70/15/15 with seed 42 (docs/DATASETS.md).

Writes data/omg_audio/labels_by_video.csv with columns:
split, path, link, arousal (rescaled to -1..+1), valence (-1..+1), emotion_max_vote.
OMG arousal is 0..1 in the source, so arousal = 2*a - 1.

Usage: python -I scripts/split_omg_by_video.py
"""
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data"
SRC = {"train": "omg_TrainVideos.csv", "validation": "omg_ValidationVideos.csv",
       "test": "omg_TestVideos_WithLabels.csv"}


def main():
    link_of = {}  # (official split, video id) -> YouTube link
    for split, name in SRC.items():
        with open(ROOT / "omg-emotion" / name, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                link_of[(split, r["video"])] = r["link"]

    with open(ROOT / "omg_audio" / "labels.csv", encoding="utf-8") as f:
        clips = list(csv.DictReader(f))
    for c in clips:
        video = Path(c["path"].replace("\\", "/")).parent.name
        c["link"] = link_of[(c["split"], video)]

    links = sorted({c["link"] for c in clips})
    random.Random(42).shuffle(links)
    n = len(links)
    cut1, cut2 = round(n * 0.70), round(n * 0.85)
    new = {l: "train" for l in links[:cut1]}
    new.update({l: "val" for l in links[cut1:cut2]})
    new.update({l: "test" for l in links[cut2:]})

    out = ROOT / "omg_audio" / "labels_by_video.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["split", "path", "link", "arousal", "valence", "emotion_max_vote"])
        for c in clips:
            w.writerow([new[c["link"]], c["path"], c["link"],
                        round(2 * float(c["arousal"]) - 1, 6), c["valence"],
                        c["emotion_max_vote"]])

    for s in ("train", "val", "test"):
        k = [c for c in clips if new[c["link"]] == s]
        print(f"{s}: {len({c['link'] for c in k})} videos, {len(k)} clips")
    print("wrote", out)


if __name__ == "__main__":
    main()
