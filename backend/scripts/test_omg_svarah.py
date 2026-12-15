"""Two test-only checks (run after the locked test, 14 Dec). Settings fixed before running, nothing tuned:

1. OMG-Emotion test (split by YouTube video, 410 clips): our arousal and valence, averaged over the speech
   seconds of each clip, against the human ratings (labels_by_video.csv, both on -1..+1). Score: CCC.
   Yardstick on the same clips: audEERING's model (data/feats/audeering.csv, rescaled to -1..+1).
2. Svarah (calm Indian English, test only): share of speech seconds read as distressed, and share of
   clips where the latch would hand off. Each clip is one short "call"; the latch needs 2 of the last 3 s.

Model frozen: e2v-gru calls_e2v_s42 at the reported m, sound tagger on. Phone filter on and off.
    python -I scripts/test_omg_svarah.py [n]      # n > 0: trial on n clips of each
Writes results/test_omg.json and results/test_svarah.json.
"""
import csv
import io
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from lucent.pipeline import SR, Call, make_detector  # noqa: E402
from lucent.tagger import SoundTagger  # noqa: E402
from phone_sim import DATA, _load, resample  # noqa: E402

OUT = ROOT / "results"
TRIAL = "_trial" if len(sys.argv) > 1 and int(sys.argv[1]) else ""


def ccc(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(2 * np.cov(x, y, bias=True)[0, 1] / (x.var() + y.var() + (x.mean() - y.mean()) ** 2))


def pad(x):
    return np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)]).astype(np.float32)


def omg(det, limit):
    test = {r["path"] for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] == "omg" and r["split"] == "test"}
    human = {"omg_audio/" + r["path"].replace("\\", "/"): (float(r["arousal"]), float(r["valence"]))
             for r in csv.DictReader(open(DATA / "omg_audio" / "labels_by_video.csv", encoding="utf-8"))}
    aud = {r["path"]: (float(r["arousal"]) * 2 - 1, float(r["valence"]) * 2 - 1)
           for r in csv.DictReader(open(DATA / "feats" / "audeering.csv", encoding="utf-8"))}
    paths = sorted(p for p in test if p in human)
    if limit:
        paths = paths[:limit]
    rows = []
    for i, p in enumerate(paths):
        x = pad(_load(DATA / p))
        row = {"path": p, "human": human[p], "audeering": aud.get(p)}
        for name, ph in (("on", True), ("off", False)):
            av = [(s["arousal"], s["valence"]) for s in Call(det, phone=ph).feed(x)
                  if s["speech"] and s["arousal"] is not None]
            row[name] = np.mean(av, 0).tolist() if av else None
        rows.append(row)
        if i % 50 == 0:
            print("omg", i, "/", len(paths), flush=True)
    res = {"label": "run after the locked test (14 Dec)", "clips": len(paths)}
    for name in ("on", "off"):
        ok = [r for r in rows if r[name]]
        res[f"ours_filter_{name}"] = {"clips": len(ok),
                                      "ccc_arousal": ccc([r[name][0] for r in ok], [r["human"][0] for r in ok]),
                                      "ccc_valence": ccc([r[name][1] for r in ok], [r["human"][1] for r in ok])}
    ok = [r for r in rows if r["audeering"]]
    res["audeering_clean"] = {"clips": len(ok),
                              "ccc_arousal": ccc([r["audeering"][0] for r in ok], [r["human"][0] for r in ok]),
                              "ccc_valence": ccc([r["audeering"][1] for r in ok], [r["human"][1] for r in ok])}
    (OUT / f"test_omg{TRIAL}.json").write_text(json.dumps({"summary": res, "rows": rows}), encoding="utf-8")
    print("RESULT omg", json.dumps(res), flush=True)


def svarah(det, tagger, limit):
    import ckpt
    import pyarrow.parquet as pq
    clips = []
    for f in sorted((DATA / "svarah").glob("test-*.parquet")):
        t = pq.read_table(f, columns=["audio_filepath", "gender"]).to_pylist()
        clips += t
    if limit:
        clips = clips[:limit]
    res = {"label": "run after the locked test (14 Dec)", "clips": len(clips)}
    for name, ph in (("on", True), ("off", False)):
        ck = f"svarah_{name}{TRIAL}"
        st = ckpt.load(ck, {"i": 0, "secs": 0, "dist": 0, "handoffs": 0})
        secs, dist, handoffs = st["secs"], st["dist"], st["handoffs"]
        for i, c in enumerate(clips):
            if i < st["i"]:
                continue
            x, sr = sf.read(io.BytesIO(c["audio_filepath"]["bytes"]), dtype="float32", always_2d=False)
            if x.ndim > 1:
                x = x.mean(1)
            x = pad(resample(x, sr, SR) if sr != SR else x)
            call, hand = Call(det, tagger, phone=ph), False
            for s in call.feed(x):
                if s["speech"]:
                    secs += 1
                    dist += int(det.scaled(s["p"]).argmax() == 2)
                hand = hand or bool(s.get("latched"))
            handoffs += hand
            if (i + 1) % 100 == 0 or i + 1 == len(clips):
                ckpt.save(ck, {"i": i + 1, "secs": secs, "dist": dist, "handoffs": handoffs})
            if i % 500 == 0:
                print("svarah", name, i, "/", len(clips), flush=True)
        res[f"filter_{name}"] = {"speech_seconds": secs, "seconds_read_distressed": dist / max(secs, 1),
                                 "clips_handed_off": handoffs / len(clips)}
        (OUT / f"test_svarah{TRIAL}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")  # keep each half
    (OUT / f"test_svarah{TRIAL}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("RESULT svarah", json.dumps(res), flush=True)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    det = make_detector("e2v-gru", "calls_e2v_s42")
    omg(det, n)
    svarah(det, SoundTagger(device=det.dev), n)
