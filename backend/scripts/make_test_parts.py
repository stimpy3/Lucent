"""Split the locked test people into 4 fixed, balanced quarters (12 Dec). Quarter 1 is a trial run.

Uses only who is in the test split and how many clips each has (data/splits.csv): no audio is opened,
no model is run, no result is read. Every quarter gets a mix of datasets (so languages), genders and people.
  calls=1  people with >= 6 calm and >= 2 angry or distressed clips: practice calls are built from them
  calls=0  everyone else (e.g. MaSERC: ~6 clips each): scored on clips only
  part 0   whole sets, run once at the end (not made of people): Svarah, MUSAN, Nonspeech7k
A dataset with 4 people or fewer is dealt to quarters 1, 2, 3, 4 in turn, so quarter 1 gets at least one
person of every language that has two or more people. Bigger datasets go to the quarter that has the fewest
of that dataset, then the fewest of that gender, then the fewest people in total.
Writes data/test_parts.csv (git-ignored) and prints its SHA-256: record it in PLAN.md before running.
    python -I scripts/make_test_parts.py            # refuses to overwrite an existing file
"""
import csv
import hashlib
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT.parent / "data"
SEED = 20261212
STATES = ("calm", "angry", "distressed")
LANGUAGE = {"crema-d": "English", "ravdess": "English", "subesco": "Bengali", "maserc": "Marathi",
            "hindi_kaggle": "Hindi", "bhavvani": "Hindi", "emota": "Tamil", "rasa_tamil": "Tamil",
            "indian_english_emo": "Indian English", "omg": "English (web video)", "vocalsound": "none"}
WHOLE = {"svarah", "musan", "nonspeech7k"}
OUT = DATA / "test_parts.csv"
TINY = 4


def main():
    if OUT.exists():
        sys.exit(f"{OUT} already exists. The parts are fixed once made; do not remake them.")
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")) if r["split"] == "test"]
    states, gender = defaultdict(Counter), {}
    for r in rows:
        if r["dataset"] in WHOLE:
            continue
        key = (r["dataset"], r["speaker"])
        gender[key] = r["gender"] or "?"
        if r["state"] in STATES:
            states[key][r["state"]] += 1
    people = []
    for key in sorted(gender):
        c = states[key]
        calls = c["calm"] >= 6 and (c["angry"] >= 2 or c["distressed"] >= 2)
        people.append({"dataset": key[0], "speaker": key[1], "language": LANGUAGE.get(key[0], "?"),
                       "gender": gender[key], "calls": int(calls), "part": 0})
    by_ds = defaultdict(list)
    for o in people:
        by_ds[o["dataset"]].append(o)
    rng = random.Random(SEED)
    n_ds, n_g, n_all, flips = Counter(), Counter(), Counter(), 0
    for d in sorted(by_ds, key=lambda d: (len(by_ds[d]) > TINY, d)):       # tiny datasets first
        by_g = defaultdict(list)
        for o in rng.sample(by_ds[d], len(by_ds[d])):
            by_g[o["gender"]].append(o)
        seq, flip = [], flips % 2
        while any(by_g.values()):                                           # genders take turns
            for g in sorted(by_g, key=lambda g: (-len(by_g[g]), g), reverse=bool(flip)):
                if by_g[g]:
                    seq.append(by_g[g].pop())
        flips += len(seq) <= TINY                                           # small datasets lead with the other gender in turn
        for i, o in enumerate(seq):
            if len(seq) <= TINY:
                q = i % 4 + 1
            else:
                q = min(range(1, 5), key=lambda k: (n_ds[(d, k)], n_g[(d, o["gender"], k)], n_all[k], rng.random()))
            o["part"] = q
            n_ds[(d, q)] += 1
            n_g[(d, o["gender"], q)] += 1
            n_all[q] += 1
    people += [{"dataset": w, "speaker": "", "language": "?", "gender": "?", "calls": 0, "part": 0} for w in sorted(WHOLE)]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["dataset", "speaker", "language", "gender", "calls", "part"])
        w.writeheader()
        w.writerows(people)
    print("sha256", hashlib.sha256(OUT.read_bytes()).hexdigest())
    for k in range(1, 5):
        q = [o for o in people if o["part"] == k]
        cp = [o for o in q if o["calls"]]
        print(f"part {k}: {len(q)} people, {len(cp)} make calls | languages {dict(sorted(Counter(o['language'] for o in cp).items()))}"
              f" | gender {dict(sorted(Counter(o['gender'] for o in cp).items()))}")


if __name__ == "__main__":
    main()
