"""Turn BhavVani Drive zips into 16 kHz mono WAVs and a labels file.

Usage: python -I scripts/extract_bhavvani_audio.py ZIP [ZIP ...]

For each zip: unzip the videos to data/bhavvani/videos, pull the audio out with
ffmpeg (16 kHz mono WAV, no video, so no faces are kept), delete each video
once its WAV exists. Then rebuild data/bhavvani/labels.csv from the HF label
files (ag2003/bhavvani: train/val/test.csv) for every WAV present.
Safe to re-run: existing WAVs are skipped. Never play these clips (PLAN.md, part 2).
"""
import csv
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "data" / "bhavvani"
VIDEOS, AUDIO, LABELS = ROOT / "videos", ROOT / "audio", ROOT / "labels"


def to_wav(video: Path) -> str:
    split = video.parent.name.lower()
    out = AUDIO / split / (video.stem + ".wav")
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(
            ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(video),
             "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(out)],
            capture_output=True, text=True)
        if r.returncode != 0 or not out.exists():
            out.unlink(missing_ok=True)
            return f"FAIL {video.name}: {r.stderr.strip()[:200]}"
    video.unlink()
    return "ok"


def main(zips):
    for z in zips:
        with zipfile.ZipFile(z) as zf:
            members = [m for m in zf.namelist() if m.lower().endswith(".mp4")]
            for m in members:  # guard against paths escaping the folder
                if ".." in Path(m).parts or Path(m).is_absolute():
                    sys.exit(f"unsafe path in {z}: {m}")
            zf.extractall(VIDEOS, members)
        vids = sorted(VIDEOS.rglob("*.mp4"))
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(to_wav, vids))
        fails = [r for r in res if r != "ok"]
        print(f"{Path(z).name}: {len(res) - len(fails)} ok, {len(fails)} failed")
        for f in fails[:10]:
            print(" ", f)

    rows, missing = [], 0
    for split in ("train", "val", "test"):
        with open(LABELS / f"{split}.csv", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                wav = AUDIO / split / (Path(r["Audio File"]).stem + ".wav")
                if wav.exists():
                    rows.append({"split": split,
                                 "path": wav.relative_to(ROOT).as_posix(),
                                 "speaker": r["Speaker"].strip(),
                                 "gender": r["Gender"].strip(),
                                 "emotion": r["Final Annotation"].strip()})
                else:
                    missing += 1
    with open(ROOT / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["split", "path", "speaker", "gender", "emotion"])
        w.writeheader()
        w.writerows(rows)
    wavs = sum(1 for _ in AUDIO.rglob("*.wav"))
    print(f"labels.csv: {len(rows)} labelled clips; {wavs} WAVs on disk; "
          f"{missing} labels still without audio")


if __name__ == "__main__":
    main(sys.argv[1:])
