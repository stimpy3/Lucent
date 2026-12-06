"""Download OMG-Emotion audio slowly and cut it into labelled clips.

For each YouTube video in the OMG split files:
  1. download audio only (no video, no login),
  2. cut each utterance into a 16 kHz mono WAV,
  3. delete the full download.

Stops at once if YouTube asks to confirm you're not a bot; it never tries to get around that.
Safe to re-run: finished videos are skipped.

Usage: python scripts/fetch_omg_audio.py
"""
import csv
import json
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OMG = ROOT / "data" / "omg-emotion"
OUT = ROOT / "data" / "omg_audio"
TMP = OUT / "_tmp"
SPLITS = {
    "train": "omg_TrainVideos.csv",
    "validation": "omg_ValidationVideos.csv",
    "test": "omg_TestVideos_WithLabels.csv",
}
# Age-restricted videos ("Sign in to confirm your age") are skipped as unavailable, not signed into.
BOT_SIGNS = ("not a bot", "http error 429", "too many requests")
PAUSE = (8, 15)  # seconds between videos


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def download(link, video_id):
    """Return (path or None, error text)."""
    for old in TMP.glob(video_id + ".*"):
        old.unlink()
    cmd = [sys.executable, "-m", "yt_dlp", "-f", "bestaudio/best", "--no-playlist",
           "--socket-timeout", "20", "--retries", "3", "--quiet", "--no-warnings",
           "-o", str(TMP / (video_id + ".%(ext)s")), link]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    files = [p for p in TMP.glob(video_id + ".*") if not p.name.endswith(".part")]
    return (files[0] if r.returncode == 0 and files else None), (r.stderr or "").strip()


def cut(src, start, end, dst):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
           "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", str(dst)]
    return subprocess.run(cmd, capture_output=True).returncode == 0 and dst.exists()


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    status_path = OUT / "status.json"
    status = json.loads(status_path.read_text()) if status_path.exists() else {}

    videos = {}  # video_id -> (link, split, [rows])
    for split, name in SPLITS.items():
        with open(OMG / name, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                v = videos.setdefault(row["video"], (row["link"], split, []))
                v[2].append(row)

    rows_out = []
    todo = [v for v in videos if v not in status]
    log(f"{len(videos)} videos, {len(todo)} to do")

    for i, vid in enumerate(todo, 1):
        link, split, rows = videos[vid]
        path, err = download(link, vid)
        if path is None:
            low = err.lower()
            if any(s in low for s in BOT_SIGNS):
                log(f"STOPPED: YouTube bot check or rate limit on {vid}: {err[:200]}")
                status_path.write_text(json.dumps(status, indent=1))
                sys.exit(2)
            status[vid] = "unavailable"
            log(f"[{i}/{len(todo)}] {vid} unavailable: {err[:120]}")
        else:
            ok = 0
            for r in rows:
                dst_dir = OUT / split / vid
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst = dst_dir / (Path(r["utterance"]).stem + ".wav")
                if cut(path, float(r["start"]), float(r["end"]), dst):
                    ok += 1
            path.unlink()
            status[vid] = f"ok {ok}/{len(rows)}"
            log(f"[{i}/{len(todo)}] {vid} {split}: {ok}/{len(rows)} clips")
        status_path.write_text(json.dumps(status, indent=1))
        time.sleep(random.uniform(*PAUSE))

    # Label file for every clip that exists
    for split, name in SPLITS.items():
        with open(OMG / name, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                wav = OUT / split / r["video"] / (Path(r["utterance"]).stem + ".wav")
                if wav.exists():
                    rows_out.append({"split": split, "path": str(wav.relative_to(OUT)),
                                     "arousal": r["arousal"], "valence": r["valence"],
                                     "emotion_max_vote": r["EmotionMaxVote"]})
    with open(OUT / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["split", "path", "arousal", "valence", "emotion_max_vote"])
        w.writeheader()
        w.writerows(rows_out)
    done = sum(1 for s in status.values() if s.startswith("ok"))
    log(f"DONE: {done}/{len(videos)} videos available, {len(rows_out)} clips in labels.csv")
    TMP.rmdir() if not any(TMP.iterdir()) else None


if __name__ == "__main__":
    main()
