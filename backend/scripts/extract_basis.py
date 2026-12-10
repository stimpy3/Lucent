"""Extract a Basis Global Emotions locale to WAVs + labels.csv.

Basis Global Emotions (basis-ai/basis-global-emotions), Basis Data License 1.0: research and
commercial use OK; NO redistribution of the audio; never try to identify or contact a speaker.
Demo/presentation excerpts are allowed: clips up to 30 s each, at most 5 min per publication,
with attribution, and not identifying anyone (licence section 4).

Download first (only the locale you need), e.g. Hindi:
    snapshot_download('basis-ai/basis-global-emotions', repo_type='dataset',
                      allow_patterns=['data/hi-IN/*'], local_dir='data/basis')
Then:
    python -I scripts/extract_basis.py hi-IN

Writes data/basis/<locale>/audio/<recording_id>.wav (16 kHz mono) and data/basis/<locale>/labels.csv.
"""
import csv
import io
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf


def resample(x, sr_from, sr_to):
    """Polyphase resampling with scipy (soxr is blocked by Windows Smart App Control)."""
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(int(sr_from), int(sr_to))
    return resample_poly(x, int(sr_to) // g, int(sr_from) // g).astype("float32")

BASE = Path(__file__).resolve().parent.parent / "data" / "basis"
COLS = ["recording_id", "series_id", "intensity", "speaker_id", "gender", "age_band", "steer",
        "nonverbal_cues", "duration_s", "nisqa_mos", "nisqa_noise"]


def main(locale):
    src = BASE / "data" / locale
    out = BASE / locale
    (out / "audio").mkdir(parents=True, exist_ok=True)
    rows = []
    for f in sorted(src.glob("*.parquet")):
        pf = pq.ParquetFile(f)
        for batch in pf.iter_batches(batch_size=50):
            for r in batch.to_pylist():
                dst = out / "audio" / f"{r['recording_id']}.wav"
                if not dst.exists():
                    x, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
                    if x.ndim > 1:
                        x = x.mean(axis=1)
                    x = resample(x, sr, 16000) if sr != 16000 else x
                    sf.write(dst, np.clip(x, -1, 1), 16000, subtype="PCM_16")
                row = {k: r[k] for k in COLS}
                row["nonverbal_cues"] = ";".join(r["nonverbal_cues"] or [])
                row["path"] = dst.relative_to(out).as_posix()
                rows.append(row)
        del pf
    with open(out / "labels.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["path"] + COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"{locale}: {len(rows)} clips, {len({r['speaker_id'] for r in rows})} speakers -> {out}")


if __name__ == "__main__":
    main(sys.argv[1])
