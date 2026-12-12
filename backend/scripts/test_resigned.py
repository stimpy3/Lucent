"""Resigned rule comparison (12 Dec). VALIDATION people only (CREMA-D and RAVDESS); the test set is never read.

Each call: an "engaged" opening (the caller's own normal), then one of:
  sad      mildly sad clips, the stand-in for resigned      -> should flag
  neutral  more neutral clips                               -> should not (CREMA-D)
  quieter  the same neutral clips 6 dB quieter              -> should not (CREMA-D)
  calm     relaxed "calm" acted clips                       -> should not (RAVDESS)

  python -I scripts/test_resigned.py run     # audio through the live pipeline, saves per-second numbers
  python -I scripts/test_resigned.py score   # the pre-set rule on those numbers
Everything is written to data/resigned_test/ (git-ignored).
"""
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "data" / "resigned_test"

PREREG = """Resigned rule comparison. Written 12 Dec BEFORE running.
Validation people only: 14 CREMA-D, 4 RAVDESS. Model unchanged (e2v-gru calls_e2v_s42, m = 0.4). 3 draws per person.
Opening: CREMA-D 6 neutral + 3 happy clips; RAVDESS 4 neutral + 8 happy. Then: sad / neutral / quieter (-6 dB) / calm.
A call is used only if its opening has at least 15 speaking seconds.

Methods, each a score per second (higher = more resigned), from the last 5 speaking seconds against the first 15:
 A current rule: min(arousal drop / 0.15, loudness drop dB / 4). As built = score >= 1.
 B vectors: cosine distance between the mean emotion2vec vector now and at the start.
 C voice: min(relative drop in pitch spread / 0.3, arousal drop / 0.15).
 D combined: mean of (vector distance, arousal drop, loudness drop, pitch-spread drop), each divided by its
   spread over the calm calls of the tuning half.
As in the product, a second can flag only when the model reads it as calm. A call flags if any second of its
second half passes the cut-off.

Rule: people are split into two halves (alternating by ID within each dataset). Each cut-off is the lowest that
flags at most 5% of the tuning half's calm calls (neutral + quieter + calm); it is then scored on the other half,
and the halves swap. Winner = highest share of sad calls flagged on the held-out halves, provided its held-out
false flags are at most 10%. A method replaces the current rule only if it catches at least 15 points more.
Also reported: how many sad calls the model alone already reads as distressed (2 of 3 seconds), and A as built.
Limits: acted clips; sad stands in for resigned; 18 people, so ranges are wide.
"""


def make_calls():
    from lucent.simcalls import DATA
    pool = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8")):
        if r["split"] != "val" or r["dataset"] not in ("crema-d", "ravdess"):
            continue
        n = Path(r["path"]).stem
        if r["dataset"] == "crema-d":
            p = n.split("_")
            key = (p[2], p[3])
        else:
            p = n.split("-")
            key = (p[2], p[3])
        pool[(r["dataset"], r["speaker"])][key].append(r["path"])
    calls = []
    for who in sorted(pool):
        ds, cl = who[0], pool[who]
        for draw in range(3):
            rng = random.Random(f"{who}-{draw}")
            pick = lambda keys, n: rng.sample(sorted(x for k in keys for x in cl.get(k, [])), n)
            if ds == "crema-d":
                neu = pick([("NEU", "XX")], min(12, len(cl[("NEU", "XX")])))   # one person has 11
                opening = neu[:6] + pick([("HAP", "XX"), ("HAP", "LO")], 3)
                rng.shuffle(opening)
                tails = {"sad": (pick([("SAD", "XX"), ("SAD", "LO")], 6), 0.0),
                         "neutral": (neu[6:], 0.0), "quieter": (neu[6:], -6.0)}
            else:
                opening = pick([("01", "01")], 4) + pick([("03", "01"), ("03", "02")], 8)
                rng.shuffle(opening)
                tails = {"sad": (pick([("04", "01")], 4), 0.0), "calm": (pick([("02", "01"), ("02", "02")], 6), 0.0)}
            for kind, (tail, db) in tails.items():
                calls.append({"ds": ds, "speaker": who[1], "draw": draw, "kind": kind,
                              "opening": opening, "tail": tail, "tail_db": db})
    return calls


def pitch_track(x, sr=16000):
    """Pitch in semitones for each voiced 40 ms frame (autocorrelation, 70-400 Hz)."""
    n, hop, lo, hi = 640, 160, sr // 400, sr // 70
    out = []
    for s in range(0, len(x) - n + 1, hop):
        f = x[s:s + n] - x[s:s + n].mean()
        e = float(f @ f)
        if e < 1e-4:
            continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(f, 2 * n)) ** 2)[:hi + 1] / e
        lag = lo + int(ac[lo:hi + 1].argmax())
        if ac[lag] > 0.45:
            out.append(12 * np.log2(sr / lag / 100.0))
    return out


def run():
    from lucent import brief_states
    from lucent.pipeline import SR, Call, make_detector
    from lucent.simcalls import DATA
    from phone_sim import _load

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "prereg.txt").write_text(PREREG, encoding="utf-8")
    calls = make_calls()
    print("calls:", len(calls), flush=True)
    det = make_detector("e2v-gru", "calls_e2v_s42", None)
    sec = {}
    orig_step, orig_infer = brief_states.BriefStates.step, det.infer

    def step(self, model_state, arousal, valence, db):
        sec.update(state=model_state, arousal=float(arousal), db=float(db))
        return orig_step(self, model_state, arousal, valence, db)

    def infer(window, n_new, hidden):
        sec["vec"] = det.fx.frames(window).mean(0).reshape(-1).float().cpu().numpy()
        sec["pitch"] = pitch_track(np.asarray(window[-n_new:], np.float32))
        return orig_infer(window, n_new, hidden)

    brief_states.BriefStates.step = step
    det.infer = infer
    meta, vecs = [], []
    for i, c in enumerate(calls):
        head = np.concatenate([_load(DATA / p) for p in c["opening"]]).astype(np.float32)
        tail = np.concatenate([_load(DATA / p) for p in c["tail"]]).astype(np.float32) * 10 ** (c["tail_db"] / 20)
        wav = np.concatenate([head, tail.astype(np.float32)])
        call, rows, boundary = Call(det), [], len(head) / SR
        for s in range(0, len(wav), SR // 2):
            sec.clear()
            for r in call.feed(wav[s:s + SR // 2]):
                if "vec" in sec and r["speech"]:
                    rows.append({"t": r["t"], "tail": r["t"] > boundary, "state": sec["state"],
                                 "arousal": sec["arousal"], "db": sec["db"], "pitch": sec["pitch"],
                                 "v": len(vecs)})
                    vecs.append(sec.pop("vec"))
        meta.append({**{k: c[k] for k in ("ds", "speaker", "draw", "kind")}, "seconds": rows})
        if i % 10 == 0:
            print("call", i, flush=True)
    np.save(OUT / "vectors.npy", np.stack(vecs))
    (OUT / "seconds.json").write_text(json.dumps(meta), encoding="utf-8")
    print("saved", len(vecs), "speaking seconds", flush=True)


def features(call, vecs):
    """Per tail second: (model reading, vector distance, arousal drop, dB drop, pitch-spread drop, relative)."""
    from lucent.brief_states import majority_of_parts
    rows = call["seconds"]
    head = [r for r in rows if not r["tail"]]
    if len(head) < 15:
        return None
    base = rows[:15]
    ba = majority_of_parts([r["arousal"] for r in base])
    bdb = majority_of_parts([r["db"] for r in base], avg=np.median)
    bv = vecs[[r["v"] for r in base]].mean(0)
    spread = lambda rs: float(np.std(p)) if len(p := [x for r in rs for x in r["pitch"]]) > 10 else np.nan
    bsd = float(np.nanmedian([spread(base[i:i + 5]) for i in (0, 5, 10)]))
    out = []
    for i in range(19, len(rows)):
        if not rows[i]["tail"]:
            continue
        last = rows[i - 4:i + 1]
        v = vecs[[r["v"] for r in last]].mean(0)
        dist = 1 - float(v @ bv / (np.linalg.norm(v) * np.linalg.norm(bv)))
        sd = spread(last)
        dsd = 0.0 if np.isnan(sd) or np.isnan(bsd) else bsd - sd
        out.append((rows[i]["state"], dist, ba - np.mean([r["arousal"] for r in last]),
                    bdb - np.mean([r["db"] for r in last]), dsd, dsd / bsd if bsd > 0 else 0.0))
    return out


def scores(f, scale):
    """Call score per method: the highest over the second half's calm-read seconds."""
    calm = [x for x in f if x[0] == "calm"]
    one = {"A current": lambda x: min(x[2] / 0.15, x[3] / 4.0),
           "B vectors": lambda x: x[1],
           "C voice": lambda x: min(x[5] / 0.3, x[2] / 0.15),
           "D combined": lambda x: float(np.mean([x[k] / scale[k] for k in (1, 2, 3, 4)]))}
    return {m: max((fn(x) for x in calm), default=-np.inf) for m, fn in one.items()}


def score():
    meta = json.loads((OUT / "seconds.json").read_text(encoding="utf-8"))
    vecs = np.load(OUT / "vectors.npy")
    calls = []
    for c in meta:
        f = features(c, vecs)
        if f:
            calls.append({**c, "f": f})
    people = sorted({(c["ds"], c["speaker"]) for c in calls})
    half = {p: i % 2 for ds in ("crema-d", "ravdess")
            for i, p in enumerate([q for q in people if q[0] == ds])}
    methods = ["A current", "B vectors", "C voice", "D combined"]
    held = {m: defaultdict(list) for m in methods}
    for tune in (0, 1):
        calm = [c for c in calls if half[(c["ds"], c["speaker"])] == tune and c["kind"] != "sad"]
        scale = {k: float(np.std([x[k] for c in calm for x in c["f"]])) or 1.0 for k in (1, 2, 3, 4)}
        for m in methods:
            s = np.sort([scores(c["f"], scale)[m] for c in calm])[::-1]
            cut = s[int(0.05 * len(s))]          # flag only above this: at most 5% of the tuning calm calls
            for c in calls:
                if half[(c["ds"], c["speaker"])] != tune:
                    held[m][c["kind"]].append(bool(scores(c["f"], scale)[m] > cut))
    res = {"calls_used": len(calls), "calls_total": len(meta), "people": len(people), "held_out": {}}
    for m in methods:
        calm = [x for k, v in held[m].items() if k != "sad" for x in v]
        res["held_out"][m] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(held[m].items())} | {
            "sad_flagged": round(float(np.mean(held[m]["sad"])), 3), "calm_flagged": round(float(np.mean(calm)), 3)}
    built = defaultdict(list)
    model = defaultdict(list)
    one = {k: 1.0 for k in (1, 2, 3, 4)}
    for c in calls:
        built[c["kind"]].append(bool(scores(c["f"], one)["A current"] >= 1))
        d = [x[0] == "distressed" for x in c["f"]]
        model[c["kind"]].append(any(sum(d[max(0, i - 2):i + 1]) >= 2 for i in range(len(d))))
    res["current_rule_as_built"] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(built.items())}
    res["model_reads_distressed_2_of_3"] = {k: f"{sum(v)}/{len(v)}" for k, v in sorted(model.items())}
    res["sad_calls_current_rule_adds_beyond_model"] = sum(a and not b for a, b in zip(built["sad"], model["sad"]))
    (OUT / "results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]]()
