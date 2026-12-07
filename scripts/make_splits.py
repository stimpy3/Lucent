"""Make the locked train / validation / test split for every dataset.

Rule: no person's voice in two parts. Split by speaker, seed 42, balanced by gender
where gender is known. Clips whose speaker we cannot identify are dropped.

Writes data/splits.csv: dataset, path (relative to data/), speaker, gender, split, state, emotion.
state is one of calm / angry / distressed, or blank (no state label, e.g. OMG, non-speech).
Also runs leak checks: speaker overlap, and identical audio files in two parts.

Usage: python -I scripts/make_splits.py            (from the project folder)
Rules and reasons: docs/protocol.md, docs/splits.md.
"""
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
SEED = 42
rows = []  # dicts: dataset, path, speaker, gender, split, state, emotion


def add(dataset, path, speaker, gender, split, state, emotion):
    rows.append({"dataset": dataset, "path": Path(path).relative_to(DATA).as_posix(),
                 "speaker": str(speaker), "gender": gender, "split": split,
                 "state": state, "emotion": emotion})


def split_speakers(spk_gender, n_val, n_test, salt):
    """spk_gender: {speaker: gender}. n_val / n_test per gender (dict) or total (int, no gender).
    Returns {speaker: split}."""
    rng = random.Random(f"{SEED}-{salt}")
    out = {}
    by_g = defaultdict(list)
    for s, g in spk_gender.items():
        by_g[g if isinstance(n_val, dict) else "all"].append(s)
    for g, spks in sorted(by_g.items()):
        spks = sorted(spks)
        rng.shuffle(spks)
        nv = n_val[g] if isinstance(n_val, dict) else n_val
        nt = n_test[g] if isinstance(n_test, dict) else n_test
        for i, s in enumerate(spks):
            out[s] = "test" if i < nt else "val" if i < nt + nv else "train"
    return out


# ---------------- trained datasets ----------------

def crema():
    demo = {r["ActorID"]: r["Sex"][0] for r in csv.DictReader(open(DATA / "crema-d/VideoDemographics.csv"))}
    emo = {"ANG": "angry", "FEA": "distressed", "SAD": "distressed", "NEU": "calm", "HAP": "calm"}
    sp = split_speakers(demo, {"M": 7, "F": 7}, {"M": 7, "F": 7}, "crema")
    for f in sorted((DATA / "crema-d/AudioWAV").glob("*.wav")):
        a, _, e, _ = f.stem.split("_")
        if e in emo:
            add("crema-d", f, a, demo[a], sp[a], emo[e], e)


def ravdess():
    emo = {"01": "calm", "02": "calm", "03": "calm", "04": "distressed", "05": "angry", "06": "distressed"}
    actors = {f"{i:02d}": ("M" if i % 2 else "F") for i in range(1, 25)}
    sp = split_speakers(actors, {"M": 2, "F": 2}, {"M": 2, "F": 2}, "ravdess")
    for f in sorted((DATA / "ravdess/audio").rglob("*.wav")):
        p = f.stem.split("-")
        if p[2] in emo:
            add("ravdess", f, p[6], actors[p[6]], sp[p[6]], emo[p[2]], p[2])


def subesco():
    emo = {"ANGRY": "angry", "FEAR": "distressed", "SAD": "distressed", "NEUTRAL": "calm", "HAPPY": "calm"}
    files = sorted((DATA / "subesco/SUBESCO").glob("*.wav"))
    spk = {"_".join(f.stem.split("_")[:2]): f.stem[0] for f in files}
    sp = split_speakers(spk, {"M": 2, "F": 2}, {"M": 2, "F": 2}, "subesco")
    for f in files:
        p = f.stem.split("_")
        s = "_".join(p[:2])
        if p[5] in emo:
            add("subesco", f, s, p[0], sp[s], emo[p[5]], p[5])


def maserc():
    """Speaker = first name. Recordings sharing a first name are kept together (they may be one
    person recorded twice). Recordings with no name are dropped (cannot be checked)."""
    emo = {"angry": "angry", "fear": "distressed", "sad": "distressed", "neutral": "calm", "happy": "calm"}
    groups = {}
    dropped = 0
    for f in sorted((DATA / "maserc/Entire Marathi Dataset Corpus").glob("*.wav")):
        m = re.match(r"^(.*)-([^-]*)-\s*\d+(?: \(\d+\))?$", f.stem)
        stem, e = m.group(1), m.group(2).strip().lower()
        name = re.sub(r"^\s*(new|student)\s*\d+\s*", "", stem, flags=re.I).strip(" ()").split()
        if not name:
            dropped += 1
            continue
        groups.setdefault(f, (name[0].lower(), e))
    spk = {g: "?" for g, _ in groups.values()}
    n = round(0.15 * len(spk))
    sp = split_speakers(spk, n, n, "maserc")
    ids = {g: f"m{i:03d}" for i, g in enumerate(sorted(spk))}  # no names in the output
    for f, (g, e) in groups.items():
        if e in emo:
            add("maserc", f, ids[g], "", sp[g], emo[e], e)
    print(f"maserc: {len(spk)} speaker groups, {dropped} clips with no speaker name dropped")


def hindi_kaggle():
    emo = {"anger": "angry", "fear": "distressed", "sad": "distressed", "neutral": "calm", "happy": "calm"}
    lab = list(csv.DictReader(open(DATA / "hindi_kaggle/labels.csv", encoding="utf-8")))
    spk = {r["speaker"]: r["gender"] for r in lab}
    sp = split_speakers(spk, {"M": 1, "F": 1}, {"M": 1, "F": 1}, "kaggle")
    for r in lab:
        if r["emotion"] in emo:
            add("hindi_kaggle", DATA / "hindi_kaggle" / r["path"], f"k{r['speaker']}", r["gender"],
                sp[r["speaker"]], emo[r["emotion"]], r["emotion"])


def bhavvani():
    """Only named speakers. Per gender, the named speaker with the fewest clips goes to test
    (keeps the most training data). No BhavVani validation: Hindi validation is the Kaggle set.
    Unnamed / 'Others' / '-' clips are dropped: they may be a test speaker."""
    emo = {"anger": "angry", "fear": "distressed", "sadness": "distressed",
           "neutral": "calm", "enjoyment": "calm"}
    lab = list(csv.DictReader(open(DATA / "bhavvani/labels.csv", encoding="utf-8")))
    for r in lab:
        r["speaker"] = r["speaker"].strip().capitalize()  # "sahil" -> "Sahil"
    named = [r for r in lab if r["speaker"] not in ("", "Others", "-", "_")]
    # A few clips carry the wrong gender; each speaker gets their majority gender.
    g_count = defaultdict(Counter)
    for r in named:
        g_count[r["speaker"]][r["gender"]] += 1
    gender = {s: c.most_common(1)[0][0] for s, c in g_count.items()}
    counts = Counter(r["speaker"] for r in named)
    code = {s: f"b{i + 1}" for i, (s, _) in enumerate(counts.most_common())}  # no names in output
    test = {min((counts[s], s) for s in counts if gender[s] == g)[1] for g in ("F", "M")}
    for r in named:
        e = r["emotion"].strip().lower()
        if e in emo:
            add("bhavvani", DATA / "bhavvani" / r["path"], code[r["speaker"]], gender[r["speaker"]],
                "test" if r["speaker"] in test else "train", emo[e], e)
    print(f"bhavvani: dropped {len(lab) - len(named)} clips with no named speaker")


def basis_hindi():
    """Basis Global Emotions, Hindi (added 7 Dec, after the 6 Dec lock; new people, so nothing else
    moves). Each speaker reads one line neutral, then medium and/or full emotion. The neutral reading
    is calm whatever the series' emotion; medium/full readings get the emotion's state.
    Other emotions (frustrated, confused, ...) are left out, matching the main grouping.
    All speakers go to TRAIN (decided 7 Dec): only ~70 usable angry/distressed clips, so a 7-person
    val/test part would hold 2 distressed clips each, too few to measure. Hindi val/test stay
    Kaggle + BhavVani."""
    lab_path = DATA / "basis/hi-IN/labels.csv"
    if not lab_path.exists():
        return
    emo = {"angry": "angry", "sad": "distressed", "afraid": "distressed", "crying": "distressed",
           "calm": "calm", "happy": "calm"}
    lab = list(csv.DictReader(open(lab_path, encoding="utf-8")))
    spk = {r["speaker_id"]: r["gender"][0].upper() for r in lab}
    sp = {s: "train" for s in spk}
    for r in lab:
        state = "calm" if r["intensity"] == "neutral" else emo.get(r["steer"], "")
        if state:
            add("basis_hindi", DATA / "basis/hi-IN" / r["path"], r["speaker_id"], spk[r["speaker_id"]],
                sp[r["speaker_id"]], state, f"{r['steer']}/{r['intensity']}")


def omg():
    for r in csv.DictReader(open(DATA / "omg_audio/labels_by_video.csv", encoding="utf-8")):
        add("omg", DATA / "omg_audio" / r["path"].replace("\\", "/"), r["link"][-11:], "",
            r["split"], "", "")


# ---------------- test-only datasets ----------------

def test_only():
    rasa = {"ANGER": "angry", "SAD": "distressed", "FEAR": "distressed", "HAPPY": "calm", "CONV": "calm"}
    for r in csv.DictReader(open(DATA / "rasa_tamil/labels.csv", encoding="utf-8")):
        add("rasa_tamil", DATA / "rasa_tamil" / r["path"], f"rasa_{r['gender'][0]}", r["gender"][0],
            "test", rasa.get(r["style"], ""), r["style"])
    emota = {"angry": "angry", "sad": "distressed", "fear": "distressed", "happy": "calm", "neutral": "calm"}
    for r in csv.DictReader(open(DATA / "emota/data/metadata.csv", encoding="utf-8")):
        add("emota", DATA / "emota/data" / r["file_name"], f"e{r['speaker_id']}", r["gender"][0].upper(),
            "test", emota.get(r["emotion"], ""), r["emotion"])
    for r in csv.DictReader(open(DATA / "indian_english_emo/Indian Corpus/metadata.csv", encoding="utf-8-sig")):
        add("indian_english_emo", DATA / "indian_english_emo/Indian Corpus" / r["file_name"],
            Path(r["file_name"]).stem, r["gender"][0].upper(), "test", "", r["emotional_tones"])
    for f in sorted((DATA / "svarah").glob("*.parquet")):
        add("svarah", f, "", "", "test", "calm", "")


# ---------------- non-speech and noise ----------------

def nonspeech():
    vs = DATA / "vocalsound"
    for part, split in (("tr", "train"), ("val", "val"), ("te", "test")):
        for d in json.load(open(vs / f"datafiles/{part}.json"))["data"]:
            f = vs / "audio_16k" / Path(d["wav"]).name
            add("vocalsound", f, d["spk_id"], d["spk_id"][0].upper(), split, "",
                f.stem.split("_")[-1])
    rng = random.Random(f"{SEED}-nonspeech7k")
    for r in csv.DictReader(open(DATA / "nonspeech7k/labels.csv", encoding="utf-8")):
        split = r["split"]
        if split == "train" and rng.random() < 0.15:
            split = "val"  # no speaker IDs in Nonspeech7k: clip-level validation split
        add("nonspeech7k", DATA / "nonspeech7k" / r["path"], "", "", split, "",
            "yawn" if r["class"] == "yawm" else r["class"])
    files = sorted((DATA / "musan/noise").rglob("*.wav"))
    random.Random(f"{SEED}-musan").shuffle(files)
    n = len(files)
    for i, f in enumerate(files):
        add("musan", f, "", "", "test" if i < n * 0.15 else "val" if i < n * 0.30 else "train", "", "noise")


# ---------------- checks ----------------

def check():
    ok = True
    by_spk = defaultdict(set)
    for r in rows:
        if r["speaker"]:
            by_spk[(r["dataset"], r["speaker"])].add(r["split"])
    bad = [k for k, v in by_spk.items() if len(v) > 1 and k[0] != "omg"]
    print("speaker in two parts:", bad or "none")
    ok &= not bad
    omg_bad = [k for k, v in by_spk.items() if k[0] == "omg" and len(v) > 1]
    print("OMG video in two parts:", omg_bad or "none")
    ok &= not omg_bad

    print("hashing audio for duplicate files ...")
    seen = defaultdict(set)
    for r in rows:
        p = DATA / r["path"]
        if p.suffix == ".parquet" or not p.exists():
            continue
        h = hashlib.md5(p.read_bytes()).hexdigest()
        seen[h].add((r["dataset"], r["split"], r["path"]))
    dups = [v for v in seen.values() if len({s for _, s, _ in v}) > 1]
    print("identical audio in two parts:", len(dups))
    for v in dups[:10]:
        print("  ", sorted(v))
    missing = [r["path"] for r in rows if not (DATA / r["path"]).exists()]
    print("missing files:", len(missing), missing[:5])
    return ok and not dups and not missing


def main():
    for fn in (crema, ravdess, subesco, maserc, hindi_kaggle, bhavvani, basis_hindi, omg, test_only, nonspeech):
        fn()
    out = DATA / "splits.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\n{len(rows)} rows -> {out}\n")
    t = defaultdict(Counter)
    spk = defaultdict(set)
    for r in rows:
        t[r["dataset"]][(r["split"], r["state"] or "-")] += 1
        spk[(r["dataset"], r["split"])].add(r["speaker"])
    for d, c in t.items():
        parts = []
        for s in ("train", "val", "test"):
            n = sum(v for (ss, _), v in c.items() if ss == s)
            if n:
                st = ", ".join(f"{k}={v}" for (ss, k), v in sorted(c.items()) if ss == s)
                parts.append(f"{s}: {n} clips / {len(spk[(d, s)] - {''})} spk ({st})")
        print(f"{d}\n   " + "\n   ".join(parts))
    print()
    print("ALL CHECKS PASSED" if check() else "CHECKS FAILED")


if __name__ == "__main__":
    main()
