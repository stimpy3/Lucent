"""Fetch Rasa (AI4Bharat) Tamil test split and keep only the clips Lucent needs.

Keeps: all emotional clips (ANGER, HAPPY, SURPRISE, SAD, FEAR, DISGUST) plus the
conversational neutral clips (CONV) as a calm reference. Saves 16 kHz mono WAVs and
labels.csv in data/rasa_tamil, then deletes the downloaded parquet files.
Needs a Hugging Face sign-in with accepted Rasa terms.

Usage: python scripts/fetch_rasa_tamil.py
"""
import csv
import io
import shutil
from pathlib import Path

import pyarrow.parquet as pq
import soundfile as sf
import soxr
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "rasa_tamil"
RAW = OUT / "_parquet"
KEEP = {"ANGER", "HAPPY", "SURPRISE", "SAD", "FEAR", "DISGUST", "CONV"}


def main():
    snapshot_download("ai4bharat/Rasa", repo_type="dataset", allow_patterns=["Tamil/test-*.parquet"],
                      local_dir=RAW)
    (OUT / "audio").mkdir(parents=True, exist_ok=True)
    rows = []
    for f in sorted(RAW.glob("Tamil/test-*.parquet")):
        table = pq.read_table(f).to_pylist()
        for r in table:
            if r["style"] not in KEEP:
                continue
            data, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
            if data.ndim > 1:
                data = data.mean(axis=1)
            if sr != 16000:
                data = soxr.resample(data, sr, 16000)
            name = Path(r["filename"]).stem + ".wav"
            sf.write(OUT / "audio" / name, data, 16000, subtype="PCM_16")
            rows.append({"path": f"audio/{name}", "style": r["style"], "gender": r["gender"],
                         "duration": r["duration"], "text": r["text"]})
        print(f.name, "done, kept so far:", len(rows), flush=True)
    with open(OUT / "labels.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "style", "gender", "duration", "text"])
        w.writeheader()
        w.writerows(rows)
    shutil.rmtree(RAW)
    print("DONE:", len(rows), "clips")


if __name__ == "__main__":
    main()
