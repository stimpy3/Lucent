"""Which measurable voice properties go with the model calling a calm clip 'distressed'?

Unit: one calm validation clip as heard in the practice calls (clip x phone condition).
Score: the model's average P(distressed) over the seconds of that clip (models/calls_gru_varied_s42).
Measurements: the 88 eGeMAPS values of the same phone copy (data/feats/egemaps.csv) + clip length.

1. Hypothesis stated BEFORE looking (from listening on 8 Dec): misread calm clips are faster/crisper,
   read-ok ones are slower with stretched words. Tested with speech-rate measures.
2. Exploratory: every measurement, but kept only if it holds in BOTH halves of the validation people
   (same A/B split as the latch check), so one lucky correlation among 88 doesn't count.

Correlations are Spearman, computed within each dataset and then averaged (weighted by clip count), so
differences between datasets (language, studio) can't create a fake link.
  python -I scripts/explain_calm_errors.py  ->  docs/report/calm_error_features.json
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.simcalls import feat_path  # noqa: E402
from tune_latch import halves, readings  # noqa: E402

MODEL = ROOT / "models" / "calls_gru_varied_s42"
OUT = ROOT / "docs" / "report" / "calm_error_features.json"
HYPOTHESIS = {"loudnessPeaksPerSec": "syllable-like beats per second (speech rate)",
              "VoicedSegmentsPerSec": "voiced stretches per second (speech rate)",
              "MeanVoicedSegmentLengthSec": "average length of a voiced stretch (stretched words)",
              "MeanUnvoicedSegmentLength": "average pause/unvoiced gap",
              "clip_seconds": "clip length"}


def names():
    import opensmile
    return opensmile.Smile(feature_set=opensmile.FeatureSet.eGeMAPSv02,
                           feature_level=opensmile.FeatureLevel.Functionals).feature_names


def clip_table():
    calls, probs = readings(MODEL, "varied")
    ia, _ = halves(calls)
    score, half, spk = defaultdict(list), {}, {}
    for i, (c, p) in enumerate(zip(calls, probs)):
        ends, t = [], 0
        for path, state, v in c["clips"]:
            t += np.load(feat_path(v, path), mmap_mode="r").shape[0]
            ends.append(t)
        for s in range(len(p)):
            k = int(np.searchsorted(ends, 10 * s + 9, side="right"))
            if k < len(c["clips"]) and c["clips"][k][1] == "calm":
                key = (c["clips"][k][0], c["clips"][k][2])
                score[key].append(float(p[s, 2]))
                half[key] = "A" if i in ia else "B"
                spk[key] = tuple(c["speaker"])
    return {k: np.mean(v) for k, v in score.items()}, half, spk


def within_dataset_rho(keys, y, X):
    """Spearman per dataset, averaged weighted by n. X: (n, f)."""
    ds = np.array([k[0].split("/")[0] for k in keys])
    out, tot = np.zeros(X.shape[1]), 0
    for d in np.unique(ds):
        m = ds == d
        if m.sum() < 15:
            continue
        for j in range(X.shape[1]):
            r = spearmanr(y[m], X[m, j]).statistic
            out[j] += (0 if np.isnan(r) else r) * m.sum()
        tot += m.sum()
    return out / max(tot, 1)


def main():
    score, half, spk = clip_table()
    feat = {(r[0], r[1]): np.array(r[2:], float) for r in csv.reader(open(ROOT / "data" / "feats" / "egemaps.csv"))}
    fn = list(names()) + ["clip_seconds"]
    keys = [k for k in score if k in feat]
    X = np.array([np.append(feat[k], np.load(feat_path(k[1], k[0]), mmap_mode="r").shape[0] / 10) for k in keys])
    y = np.array([score[k] for k in keys])
    h = np.array([half[k] for k in keys])

    rho_all = within_dataset_rho(keys, y, X)
    rho_a = within_dataset_rho([k for k, m in zip(keys, h == "A") if m], y[h == "A"], X[h == "A"])
    rho_b = within_dataset_rho([k for k, m in zip(keys, h == "B") if m], y[h == "B"], X[h == "B"])
    hindi = np.array([k[0].startswith("hindi_kaggle/") for k in keys])
    rho_hi = [spearmanr(y[hindi], X[hindi, j]).statistic for j in range(X.shape[1])]

    def row(j):
        return {"feature": fn[j], "rho_all": round(float(rho_all[j]), 3), "rho_half_A": round(float(rho_a[j]), 3),
                "rho_half_B": round(float(rho_b[j]), 3), "rho_hindi_only": round(float(rho_hi[j]), 3)}

    hyp = [dict(row(fn.index(f)), meaning=HYPOTHESIS[f]) for f in HYPOTHESIS]
    same_sign = [j for j in range(len(fn)) if np.sign(rho_a[j]) == np.sign(rho_b[j]) and min(abs(rho_a[j]), abs(rho_b[j])) >= 0.15]
    explore = [row(j) for j in sorted(same_sign, key=lambda j: -abs(rho_all[j]))[:12]]
    # Hindi: how different are misread vs read-ok clips on the hypothesis measures (medians)
    hi_y = y[hindi]
    hi_split = {}
    for f in HYPOTHESIS:
        j = fn.index(f)
        x = X[hindi, j]
        hi_split[f] = {"misread (>=50%)": round(float(np.median(x[hi_y >= 0.5])), 3),
                       "read ok (<10%)": round(float(np.median(x[hi_y < 0.1])), 3)}
    out = {"model": MODEL.name, "clips": len(keys), "hindi_clips": int(hindi.sum()),
           "hindi_misread_clips": int((hi_y >= 0.5).sum()), "hindi_ok_clips": int((hi_y < 0.1).sum()),
           "score_note": "rho > 0: higher value goes with more 'distressed' reading on calm clips",
           "hypothesis": hyp, "hindi_medians": hi_split,
           "exploratory_both_halves": explore}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
