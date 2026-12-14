"""Unheard languages again, with only neutral speech counted as calm (joy left out). Same settings as
test_more_languages.py. An extra check asked for after seeing the results; the locked-test numbers stand.
    python -I scripts/test_neutral_calm.py
"""
import collections
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import compare_side as cs  # noqa: E402

DATA = cs.DATA
JOY = {"emodb": lambda p: Path(p).name[5] == "F", "cafe": lambda p: Path(p).name.split("-")[1] == "J",
       "kannada": lambda p: Path(p).stem.split("-")[1] == "04"}


def main():
    fields = next(csv.reader(open(DATA / "splits.csv", encoding="utf-8")))
    tamil = {(r["dataset"], r["speaker"]) for r in csv.DictReader(open(DATA / "test_parts.csv", encoding="utf-8"))
             if r["language"] == "Tamil" and r["part"] in "234" and r["calls"] == "1"}
    rows, lang = [], {}

    def add(r, l):
        if r["emotion"].lower() == "happy" or (r["dataset"] in JOY and JOY[r["dataset"]](r["path"])):
            return
        lang[(r["dataset"], r["speaker"])] = l
        rows.append({k: r.get(k, "") for k in fields} | {"split": "neutral"})

    for r in csv.DictReader(open(DATA / "splits_unheard.csv", encoding="utf-8")):
        add(r, "German" if r["dataset"] == "emodb" else "French")
    for r in csv.DictReader(open(DATA / "splits_side.csv", encoding="utf-8")):
        if r["dataset"] == "kannada" and r["state"]:
            add(r, "Kannada")
    for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")):
        if (r["dataset"], r["speaker"]) in tamil and r["split"] == "test" and r["state"]:
            add(r, "Tamil")
    with open(DATA / "splits_neutral.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
    os.environ["LUCENT_SPLITS"] = "splits_neutral.csv"
    calls = cs.calls_from_audio("neutral", None, 12, 0)
    left = [p for c in calls for p, s, _ in c["clips"] if s == "calm" and c["speaker"][0] in JOY and JOY[c["speaker"][0]](p)]
    assert not left
    print("calls", len(calls), dict(collections.Counter(lang[tuple(c["speaker"])] for c in calls)), flush=True)
    det = cs.make_detector("e2v-gru", "calls_e2v_s42")
    tagger = cs.SoundTagger(device=det.dev)
    out = cs.run(det, tagger, cs.make_cry_addon(det, tagger), calls, "neutral")
    (ROOT / "results" / "unheard_calls_neutral.json").write_text(json.dumps(out), encoding="utf-8")
    for l in ("German", "Kannada", "French", "Tamil"):
        v = [x for x in out if lang[tuple(x["speaker"])] == l]
        print(f"RESULT {l} people {len({tuple(x['speaker']) for x in v})}")
        cs.line(l, v)


if __name__ == "__main__":
    main()
