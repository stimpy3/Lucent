"""Make phone-quality copies of every speech clip once, so training and feature extraction don't
re-run the slow AMR-NB codec each time.

What gets made (decided 7 Dec):
  train      2 copies per clip, each with its own random phone line:
             codec G.711 or AMR-NB (50/50, random AMR bit-rate), noise: none (1 in 3) or a
             random level between 5 and 25 dB SNR. The clean original is kept too (data/ as is).
  val, test  3 fixed copies per clip: mobile line (AMR-NB) with no noise, 20 dB, 10 dB.
             These match the report's "clean vs 20 dB vs 10 dB" rows.
Noise always comes from the clip's own split (see phone_sim.py). Every choice is seeded by the
clip path, so a rerun makes the same audio. Already-made files are skipped (safe to rerun).

Not done here: Svarah (stored as parquet; handled with the false-alarm test), VocalSound,
Nonspeech7k and MUSAN (non-speech; the noise source itself).

Output: data/phone/<copy>/<original path>.flac and data/phone_copies.csv (one row per copy).
    python -I scripts/make_phone_copies.py            # all, 6 worker processes
    python -I scripts/make_phone_copies.py --limit 30 # quick trial
"""
import argparse
import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import soundfile as sf  # noqa: E402
from phone_sim import AMR_RATES, DATA, SR, PhoneSim, _load, _rng  # noqa: E402

SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan"}
OUT = DATA / "phone"
FIELDS = ["dataset", "path", "split", "copy", "codec", "snr_db", "amr_rate", "phone_path"]


def plan(rows):
    """One job per copy, with every random choice made here (seeded by the clip path)."""
    jobs = []
    for r in rows:
        if r["split"] == "train":
            for i in (1, 2):
                rng = _rng(r["path"], f"train-copy-{i}")
                codec = "g711" if rng.random() < 0.5 else "amrnb"
                snr = None if rng.random() < 1 / 3 else round(float(rng.uniform(5, 25)), 1)
                rate = AMR_RATES[rng.integers(len(AMR_RATES))] if codec == "amrnb" else ""
                jobs.append((r, f"train{i}", codec, snr, rate))
        else:
            rate = AMR_RATES[_rng(r["path"], "eval-rate").integers(len(AMR_RATES))]
            for snr in (None, 20, 10):
                jobs.append((r, f"amrnb_{'clean' if snr is None else snr}", "amrnb", snr, rate))
    out = []
    for r, copy, codec, snr, rate in jobs:
        dst = (Path("phone") / copy / r["path"]).with_suffix(".flac").as_posix()
        out.append({"dataset": r["dataset"], "path": r["path"], "split": r["split"], "copy": copy,
                    "codec": codec, "snr_db": "" if snr is None else snr, "amr_rate": rate,
                    "phone_path": dst})
    return out


_ps = None


def work(job):
    global _ps
    dst = DATA / job["phone_path"]
    if dst.exists():
        return None
    try:
        if _ps is None:
            _ps = PhoneSim()
        x = _load(DATA / job["path"])
        snr = float(job["snr_db"]) if job["snr_db"] != "" else None
        y = _ps.apply(x, job["split"], codec=job["codec"], snr_db=snr,
                      key=f"{job['path']}|{job['copy']}", amr_rate=job["amr_rate"] or None)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.stem + ".tmp.flac")
        sf.write(tmp, y, SR, format="FLAC", subtype="PCM_16")
        tmp.replace(dst)
        return None
    except Exception as e:  # keep going; report at the end
        return f"{job['phone_path']}: {type(e).__name__}: {e}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="only the first N clips per split (trial)")
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] not in SKIP]
    if a.limit:
        rows = [r for s in ("train", "val", "test") for r in [x for x in rows if x["split"] == s][:a.limit]]
    jobs = plan(rows)
    print(f"{len(rows)} clips -> {len(jobs)} copies", flush=True)
    t, errors, done = time.time(), [], 0
    with ProcessPoolExecutor(a.workers) as ex:
        for err in ex.map(work, jobs, chunksize=16):
            done += 1
            if err:
                errors.append(err)
            if done % 2000 == 0:
                el = time.time() - t
                print(f"{done}/{len(jobs)}  {el / 60:.1f} min, ~{el / done * (len(jobs) - done) / 60:.0f} min left,"
                      f" {len(errors)} errors", flush=True)
    if not a.limit:
        with open(DATA / "phone_copies.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, FIELDS)
            w.writeheader()
            w.writerows(jobs)
    missing = sum(not (DATA / j["phone_path"]).exists() for j in jobs)
    print(f"done in {(time.time() - t) / 60:.1f} min; errors {len(errors)}; missing files {missing}")
    for e in errors[:20]:
        print("  ", e)


if __name__ == "__main__":
    main()
