"""Fetch Nonspeech7k (crying, screaming, breath, cough, laugh, sneeze, yawn).

Original: Rashid, Li & Du (2023), IET Signal Processing, Zenodo 10.5281/zenodo.6967442,
CC BY-NC-SA 4.0 (non-commercial; credit; clips from freesound.org, YouTube, Aigei).
Zenodo was down on 6 Dec 2026, so this reads the faithful Hugging Face mirror
CLAPv2/Nonspeech7k (same file names, classes and source fields, 6,289 + 725 clips).

Writes data/nonspeech7k/{train,test}/<class>/<file>.wav (16 kHz mono) and
data/nonspeech7k/labels.csv (split, path, class, source). Deletes the parquets.
For the crying/sigh red-flag tagger only: test and tune, never played in the demo.
"""
import csv
import io
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
from huggingface_hub import hf_hub_download


def resample(x, sr_from, sr_to):
    """Polyphase resampling with scipy (soxr is blocked by Windows Smart App Control)."""
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(int(sr_from), int(sr_to))
    return resample_poly(x, int(sr_to) // g, int(sr_from) // g).astype("float32")

OUT = Path(__file__).resolve().parent.parent / "data" / "nonspeech7k"


def main():
    rows = []
    for split in ("test", "train"):
        p = Path(hf_hub_download("CLAPv2/Nonspeech7k", f"{split}.parquet",
                                 repo_type="dataset", local_dir=OUT / "_parquet"))
        pf = pq.ParquetFile(p)
        for batch in pf.iter_batches(batch_size=200):
            for r in batch.to_pylist():
                if not r["augmentation_type"].startswith("Orig"):  # train says "Orignal"
                    continue
                audio, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
                if audio.ndim > 1:
                    audio = audio.mean(axis=1)
                if sr != 16000:
                    audio = resample(audio, sr, 16000)
                dst = OUT / split / r["classname"] / Path(r["filename"]).name
                dst.parent.mkdir(parents=True, exist_ok=True)
                sf.write(dst, np.clip(audio, -1, 1), 16000, subtype="PCM_16")
                rows.append({"split": split, "path": dst.relative_to(OUT).as_posix(),
                             "class": r["classname"], "source": r["source"]})
        del pf  # release the file handle (Windows) before deleting
        p.unlink()
    with open(OUT / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["split", "path", "class", "source"])
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "clips written")


if __name__ == "__main__":
    main()
