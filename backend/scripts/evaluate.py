"""The results table: every clip goes through the same `Call` the live system uses.

    python scripts/evaluate.py --engine e2v-base --cpu               # validation: run as often as needed
    python scripts/evaluate.py --engine e2v-gru --split test --part 1 --final   # locked test, quarter 1, ONCE
    (parts 1-4 come from data/test_parts.csv, made once by scripts/make_test_parts.py; each part runs once)

Reads data/splits.csv (and data/feats/audeering.csv for arousal/valence, data/phone_copies.csv for
noisy phone copies, both optional). Writes results/results_<split>.json and prints a table. A row whose
data or method does not exist reads "not attempted". The test split needs --final and a --part (1-4), and each
part refuses to run twice: it is never used to choose anything.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import numpy as np  # noqa: E402

from lucent.metrics import ccc, recall_at_false_alarm, uar  # noqa: E402
from lucent.pipeline import MODEL_STATES, SR, Call, make_detector  # noqa: E402
from phone_sim import _load  # noqa: E402

SKIP = {"svarah", "vocalsound", "nonspeech7k", "musan"}     # not speech with a state
NOISE = {"clean": None, "phone": "amrnb_clean", "phone 20 dB": "amrnb_20", "phone 10 dB": "amrnb_10"}
NOT_ATTEMPTED = "not attempted"


def run_clip(det, x):
    """One clip as a call: (P(calm, angry, distressed), arousal, valence, ms per update) or None."""
    call = Call(det)
    x = np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)])      # the live step is 1 s
    spoken = [r for r in call.feed(x) if r["speech"]]
    if not spoken:
        return None
    p = det.scaled(np.mean([r["p"] for r in spoken], 0))
    av = [(r["arousal"], r["valence"]) for r in spoken if r["arousal"] is not None]
    a, v = np.mean(av, 0) if av else (None, None)
    return p, a, v, [r["ms"] for r in spoken]


def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []


def people_in_part(data, part):
    """(dataset, speaker) pairs of one test part, from data/test_parts.csv."""
    rows = read(data / "test_parts.csv")
    if not rows:
        sys.exit("data/test_parts.csv is missing: run scripts/make_test_parts.py once.")
    from lucent.testcalls import EXCLUDED_FROM_TEST      # BhavVani dropped from the test on 12 Dec
    return {(r["dataset"], r["speaker"]) for r in rows
            if r["part"] == str(part) and r["dataset"] not in EXCLUDED_FROM_TEST}


def evaluate(det, data, split, limit=0, copy=None, part=None):
    """Scores every clip of `split` (in the given phone copy). Returns a list of per-clip rows."""
    phone = {p["path"]: p["phone_path"] for p in read(data / "phone_copies.csv") if p["copy"] == copy}
    rows = [r for r in read(data / "splits.csv")
            if r["split"] == split and r["dataset"] not in SKIP and r["state"] in MODEL_STATES]
    if part:
        keep = people_in_part(data, part)
        rows = [r for r in rows if (r["dataset"], r["speaker"]) in keep]
    if limit:
        rows = rows[:: max(1, len(rows) // limit)][:limit]
    out = []
    for r in rows:
        src = r["path"] if copy is None else phone.get(r["path"])
        if not src or not (data / src).exists():
            continue
        got = run_clip(det, _load(data / src).astype(np.float32))
        if got:
            p, a, v, ms = got
            out.append({**r, "gold": MODEL_STATES.index(r["state"]), "p": p, "a": a, "v": v, "ms": ms})
    return out


def scores(clips):
    gold = np.array([c["gold"] for c in clips])
    pred = np.array([int(c["p"].argmax()) for c in clips])
    out = {"clips": len(clips), "uar": round(uar(gold, pred), 3)}
    positive = gold == MODEL_STATES.index("distressed")
    if positive.any() and not positive.all():
        recall, cut = recall_at_false_alarm(positive, [c["p"][2] for c in clips])
        out.update(distress_recall_at_5pct_false_alarm=round(recall, 3), cut=round(cut, 3))
    return out


def by_group(clips, key):
    groups = sorted({c.get(key) for c in clips} - {None, ""})
    return {g: scores([c for c in clips if c[key] == g]) for g in groups} if len(groups) > 1 else NOT_ATTEMPTED


def table(det, data, split, limit=0, part=None):
    results = {"split": split, "part": part, "engine": det.name, "device": det.dev, "m": det.m}
    by_noise, clean = {}, []
    for name, copy in NOISE.items():
        clips = evaluate(det, data, split, limit, copy, part)
        by_noise[name] = scores(clips) if clips else NOT_ATTEMPTED
        if name == "clean":
            clean = clips
    if not clean:
        raise SystemExit(f"no readable {split} clips under {data}: is the data there?")
    results["overall"] = by_noise["clean"]
    av = {r["path"]: r for r in read(data / "feats" / "audeering.csv")}
    for key, field in (("ccc_arousal_vs_audeering", "a"), ("ccc_valence_vs_audeering", "v")):
        pairs = [(c[field], float(av[c["path"]]["arousal" if field == "a" else "valence"]) * 2 - 1)
                 for c in clean if c[field] is not None and c["path"] in av]
        results[key] = round(ccc(*zip(*pairs)), 3) if len(pairs) > 1 else NOT_ATTEMPTED
    ms = np.concatenate([c["ms"] for c in clean])
    results["latency_ms"] = {"median": round(float(np.median(ms))), "p95": round(float(np.percentile(ms, 95))),
                             "updates": len(ms)}
    results["by_noise"] = by_noise
    results["by_gender"] = by_group(clean, "gender")
    results["by_dataset_language"] = by_group(clean, "dataset")
    results["by_age_band"] = by_group(clean, "age_band")
    # Need transcripts of every clip and a text-only model; neither exists yet (docs/DELIVERABLES.md).
    results["matched_text_vs_text_only"] = NOT_ATTEMPTED
    results["word_probe"] = NOT_ATTEMPTED
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["v1", "e2v-base", "e2v-large", "e2v-gru", "e2v-clip"], default="e2v-base")
    ap.add_argument("--model", default="calls_e2v_s42")
    ap.add_argument("--m", type=float)
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--split", choices=["val", "test"], default="val")
    ap.add_argument("--final", action="store_true", help="really run the locked test set")
    ap.add_argument("--part", type=int, choices=[1, 2, 3, 4], help="test only: which quarter of the test people")
    ap.add_argument("--limit", type=int, default=0, help="a spread of this many clips, for a quick look")
    ap.add_argument("--data", type=Path, default=ROOT / "data")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    a = ap.parse_args()
    out = a.out / (f"results_test_part{a.part}.json" if a.split == "test" else f"results_{a.split}.json")
    if a.split == "test" and (not a.final or a.limit or not a.part or out.exists()):
        sys.exit("A test quarter is run once, whole, with --part N --final. "
                 + (f"It already ran: {out}" if out.exists() else "Nothing was run."))
    if a.split != "test" and a.part:
        sys.exit("--part is for the test split only.")
    det = make_detector(a.engine, a.model, "cpu" if a.cpu else None)
    if a.m is not None:
        det.m = a.m
    started = time.time()
    results = table(det, a.data, a.split, a.limit, a.part)
    results["seconds_taken"] = round(time.time() - started)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
