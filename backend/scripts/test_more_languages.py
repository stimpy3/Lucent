"""Whole calls with the current model on two more unheard languages: German (EmoDB) and Canadian French (CaFE).
Testing only, never training. Neutral + happy = calm, anger = angry, sadness + fear = distressed, others left out.
CaFE actor 07 is 15 years old and is left out. Settings as in compare_side.py (m = 0.4, phone filter off).
    python -I scripts/test_more_languages.py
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
EMODB = {"N": "calm", "F": "calm", "W": "angry", "T": "distressed", "A": "distressed"}
CAFE = {"N": "calm", "J": "calm", "C": "angry", "T": "distressed", "P": "distressed"}


def rows():
    for p in sorted((DATA / "emodb/audio_raw/wav").glob("*.wav")):
        yield "emodb", p.name[:2], "German", EMODB.get(p.name[5]), p
    for p in sorted((DATA / "cafe/audio_raw").rglob("*.wav")):
        a, emo = p.name.split("-")[:2]
        if a != "07":
            yield "cafe", a, "French", CAFE.get(emo), p


def main():
    fields = next(csv.reader(open(DATA / "splits.csv", encoding="utf-8")))
    lang = {}
    with open(DATA / "splits_unheard.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, restval="")
        w.writeheader()
        for d, s, l, state, p in rows():
            if state:
                lang[(d, s)] = l
                w.writerow({k: v for k, v in dict(dataset=d, speaker=s, state=state, split="unheard",
                                                   path=p.relative_to(DATA).as_posix()).items() if k in fields})
    os.environ["LUCENT_SPLITS"] = "splits_unheard.csv"
    calls = cs.calls_from_audio("unheard", None, 12, 0)
    print("calls", len(calls), dict(collections.Counter(lang[tuple(c["speaker"])] for c in calls)), flush=True)
    det = cs.make_detector("e2v-gru", "calls_e2v_s42")
    tagger = cs.SoundTagger(device=det.dev)
    out = cs.run(det, tagger, cs.make_cry_addon(det, tagger), calls, "unheard")
    (ROOT / "results" / "unheard_calls_de_fr.json").write_text(json.dumps(out), encoding="utf-8")
    for l in ("German", "French"):
        v = [x for x in out if lang[tuple(x["speaker"])] == l]
        print(f"RESULT {l} people {len({tuple(x['speaker']) for x in v})}")
        cs.line(l, v)


if __name__ == "__main__":
    main()
