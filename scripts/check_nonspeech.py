"""Non-speech check (9 Dec), validation parts only. Rules written before running (HOW_IT_WORKS section 14).

A. How well the sound tagger (lucent/tagger.py) finds crying, screaming, sigh, cough, sneeze, throat clearing,
   laughter, sniff, breathing, and how often it fires on calm speech.
B. Whether coughs / throat clears / sneezes (and sighs, laughs, sniffs) make OUR emotion model read angry or
   distressed, or hand off, inside a calm call, compared with a calm speech clip in the same slot.

  python -I scripts/check_nonspeech.py [--part A|B|AB] [--n 100]  -> docs/report/nonspeech_check.json
"""
import argparse
import contextlib
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = ROOT / "data"
OUT = ROOT / "docs" / "report" / "nonspeech_check.json"
SR = 16000
# dataset class -> our tagger sound
TARGET = {("vocalsound", "cough"): "cough", ("vocalsound", "throatclearing"): "throat_clearing",
          ("vocalsound", "sneeze"): "sneeze", ("vocalsound", "laughter"): "laughter", ("vocalsound", "sigh"): "sigh",
          ("vocalsound", "sniff"): "sniff", ("nonspeech7k", "crying"): "crying",
          ("nonspeech7k", "screaming"): "screaming", ("nonspeech7k", "cough"): "cough",
          ("nonspeech7k", "sneeze"): "sneeze", ("nonspeech7k", "laugh"): "laughter",
          ("nonspeech7k", "breath"): "breathing", ("nonspeech7k", "yawn"): None}


def load(path):
    w, sr = sf.read(path, dtype="float32", always_2d=True)
    w = w.mean(1)
    if sr != SR:
        w = resample_poly(w, SR, sr).astype(np.float32)
    return w


def rows():
    out = []
    for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")):
        if r["split"] == "val":
            out.append(r)
    return out


def part_a(rng):
    from lucent.tagger import SOUNDS, SoundTagger
    with contextlib.redirect_stdout(io.StringIO()):
        tag = SoundTagger()
    all_rows = rows()
    clips = [r for r in all_rows if (r["dataset"], r["emotion"]) in TARGET]
    calm = [r for r in all_rows if r["state"] == "calm" and r["dataset"] not in ("vocalsound", "nonspeech7k")]
    calm = [calm[i] for i in rng.choice(len(calm), 300, replace=False)]
    items = [(r, TARGET[(r["dataset"], r["emotion"])], r["dataset"]) for r in clips] + \
            [(r, "SPEECH(calm)", r["dataset"]) for r in calm]
    S, lab, src = [], [], []
    for i, (r, t, d) in enumerate(items):
        w = load(DATA / r["path"])
        if len(w) < 3 * SR:
            pad = 3 * SR - len(w)
            w = np.pad(w, (pad // 2, pad - pad // 2))
        starts = range(0, len(w) - 3 * SR + 1, SR)
        sc = [tag.scores(w[s:s + 3 * SR]) for s in starts]
        S.append({k: max(x[k] for x in sc) for k in SOUNDS})
        lab.append(t)
        src.append(d)
        if i % 500 == 0:
            print(f"A {i}/{len(items)}", flush=True)
    lab = np.array(lab, dtype=object)
    speech = lab == "SPEECH(calm)"
    res = {}
    for sound in ["crying", "crying_broad", "screaming", "sigh", "cough", "throat_clearing", "sneeze", "laughter", "sniff",
                  "breathing"]:
        s = np.array([x[sound] for x in S])
        pos = lab == ("crying" if sound == "crying_broad" else sound)
        cut1 = float(np.quantile(s[speech], 0.99))          # <= 1% false alarms on calm speech
        res[sound] = {"n": int(pos.sum()), "auc_vs_all_other": round(float(roc_auc_score(pos, s)), 3),
                      "hit_at_0.5": round(float((s[pos] >= 0.5).mean()), 3),
                      "false_alarm_others_at_0.5": round(float((s[~pos & ~speech] >= 0.5).mean()), 3),
                      "false_alarm_calm_speech_at_0.5": round(float((s[speech] >= 0.5).mean()), 3),
                      "cut_for_1pct_speech_false_alarm": round(cut1, 3),
                      "hit_at_that_cut": round(float((s[pos] > cut1).mean()), 3),
                      "by_dataset_hit_at_0.5": {d: round(float((s[pos & (np.array(src) == d)] >= 0.5).mean()), 3)
                                                for d in sorted(set(np.array(src)[pos]))}}
    # what the tagger thinks speech is
    res["calm_speech_mean_scores"] = {k: round(float(np.mean([x[k] for x, sp in zip(S, speech) if sp])), 3)
                                      for k in SOUNDS}
    return res


def part_b(rng, n):
    from lucent.pipeline import Call, E2VGruDetector
    with contextlib.redirect_stdout(io.StringIO()):
        det = E2VGruDetector(ROOT / "models" / "calls_e2v_s42", m=0.4)
    all_rows = rows()
    crema_calm = {}
    for r in all_rows:
        if r["dataset"] == "crema-d" and r["state"] == "calm":
            crema_calm.setdefault(r["speaker"], []).append(r["path"])
    speakers = sorted(crema_calm)
    other_calm = [r["path"] for r in all_rows if r["state"] == "calm" and r["dataset"] == "crema-d"]
    classes = ["cough", "throatclearing", "sneeze", "sigh", "laughter", "sniff"]
    picks = {c: [r["path"] for r in all_rows if r["dataset"] == "vocalsound" and r["emotion"] == c] for c in classes}
    picks = {c: [p[i] for i in rng.choice(len(p), n, replace=False)] for c, p in picks.items()}
    leads = []
    for k in range(n):                                   # the same n lead-ins for every class and the control
        spk = speakers[rng.integers(len(speakers))]
        pool, w = list(crema_calm[spk]), []
        rng.shuffle(pool)
        while sum(len(x) for x in w) < 12 * SR:
            w.append(load(DATA / pool[len(w) % len(pool)]))
        leads.append((spk, np.concatenate(w)[:12 * SR]))
    picks["CONTROL_calm_speech"] = []
    for k in range(n):
        spk = leads[k][0]
        cand = crema_calm[spk]
        picks["CONTROL_calm_speech"].append(cand[rng.integers(len(cand))])
    res = {}
    for c, paths in picks.items():
        bad, hand, spoke, states = [], [], [], {"calm": 0, "angry": 0, "distressed": 0}
        for k, p in enumerate(paths):
            clip = load(DATA / p)
            lead = leads[k][1]
            wav = np.concatenate([lead, clip, np.zeros(2 * SR, np.float32)])
            call = Call(det)
            recs = []
            for i in range(0, len(wav), SR // 2):
                recs += call.feed(wav[i:i + SR // 2])
            t0, t1 = len(lead) / SR, (len(lead) + len(clip)) / SR + 3     # windows that contain the clip
            before = any(r.get("latched") for r in recs if r["t"] <= t0)
            win = [r for r in recs if t0 < r["t"] <= t1]
            sp = [r for r in win if r["speech"]]
            for r in sp:
                states[r["reading"]["state"]] += 1
            bad.append(any(r["reading"]["state"] != "calm" for r in sp))
            hand.append((not before) and any(r.get("latched") for r in win))
            spoke.append(len(sp))
        res[c] = {"n": len(paths), "pct_with_angry_or_distressed_reading": round(100 * float(np.mean(bad)), 1),
                  "pct_handoff": round(100 * float(np.mean(hand)), 1),
                  "mean_speaking_seconds_in_window": round(float(np.mean(spoke)), 2),
                  "readings": states}
        print("B", c, res[c], flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="AB")
    ap.add_argument("--n", type=int, default=100)
    a = ap.parse_args()
    out = json.load(open(OUT)) if OUT.exists() else {}
    if "A" in a.part:
        out["A_tagger"] = part_a(np.random.default_rng(0))
        json.dump(out, open(OUT, "w"), indent=1)
        print(json.dumps(out["A_tagger"], indent=1))
    if "B" in a.part:
        out["B_our_model"] = part_b(np.random.default_rng(0), a.n)
        json.dump(out, open(OUT, "w"), indent=1)
    out["setup"] = "validation parts only; tagger untuned; our model calls_e2v_s42 at m = 0.4, clean audio"
    json.dump(out, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
