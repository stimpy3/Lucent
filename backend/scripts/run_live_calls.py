"""First full run (8 Dec): practice calls as AUDIO through the live pipeline (lucent/pipeline.py).

For each validation practice call (varied timing, seed 0), its clips' audio files are joined into one
waveform and fed in 0.5 s chunks, as a live call would arrive. Checks:
  1. Does live match training? Per-second P(distressed) live (WavLM on a 3 s window) vs offline (WavLM
     on whole clips, as in training), same model, clean audio.
  2. Handoffs: false handoffs and audible distress caught through the REAL CallGuard (lucent/latch.py).
  3. Speed: ms per update (run with --cpu for laptop-CPU timing).
Validation people only; the test set is not touched.
  python -I scripts/run_live_calls.py [--n 288] [--cpu] [--engine v1|e2v-base|e2v-large] [--seed 0]
    -> results/live_calls.json (v1) or live_calls_<engine>_s<seed>.json
  emotion2vec+ engines have no offline twin, so check 1 is skipped for them; every call keeps its
  per-second P(calm, angry, distressed), so m and the latch can be re-scored without re-running.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.pipeline import SR, Call, Detector, E2VDetector, E2VGruDetector  # noqa: E402
from lucent.simcalls import DATA, fixed_calls, load_call  # noqa: E402
from phone_sim import _load  # noqa: E402
from train_calls import predict  # noqa: E402
from tune_latch import first_distress  # noqa: E402
from compare_call_models import handoff  # noqa: E402

OUT = ROOT / "results" / "live_calls.json"
VOTES = {r["FileName"]: r["VoiceVote"] for r in
         csv.DictReader(open(DATA / "crema-d" / "processedResults" / "summaryTable.csv", encoding="utf-8"))}


def heard_calm(call):
    h = [VOTES.get(Path(p).stem, "?") in ("N", "H") for p, st, _ in call["clips"]
         if st == "distressed" and p.startswith("crema-d/")]
    return bool(h) and float(np.mean(h)) > 0.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=288, help="number of calls (spread over all 24 people)")
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--model", default="calls_e2v_s42", help="for --engine e2v-gru: folder in models/")
    ap.add_argument("--engine", choices=["v1", "e2v-base", "e2v-large", "e2v-gru", "e2v-clip"], default="v1")
    ap.add_argument("--seed", type=int, default=0, help="which set of practice calls (0 = the usual one)")
    ap.add_argument("--timing", default="varied", choices=["varied", "longcheck"],
                    help="longcheck = long anger then calm (9 Dec); every handoff there is false")
    ap.add_argument("--tags", action="store_true", help="run the sound tagger too and save its per-second scores")
    ap.add_argument("--phone", action="store_true",
                    help="phone audio: each clip through the call's phone condition (AMR-NB, noise), as in training")
    a = ap.parse_args()
    dev = "cpu" if a.cpu else None
    v1 = a.engine == "v1"
    if a.engine == "v1":
        det = Detector(device=dev)
    elif a.engine == "e2v-gru":
        det = E2VGruDetector(ROOT / "models" / a.model, device=dev)
    elif a.engine == "e2v-clip":  # no memory: clip model on each 3 s window (9 Dec)
        det = E2VGruDetector(ROOT / "models" / "gru_e2v_s42", device=dev, memory=False)
    else:
        det = E2VDetector(a.engine.split("-")[1], device=dev)
    tag = a.model.replace("calls_", "") if a.engine == "e2v-gru" and a.model != "calls_e2v_s42" else a.engine
    tag += "" if a.timing == "varied" else f"_{a.timing}"
    tag += ("_tags" if a.tags else "") + ("_phone" if a.phone else "")
    tagger = None
    if a.tags:
        from lucent.tagger import SoundTagger
        tagger = SoundTagger(device=dev)
    if a.phone:
        from phone_sim import PhoneSim
        ps = PhoneSim()
    out_path = OUT if v1 and a.seed == 0 and a.timing == "varied" else OUT.with_name(f"live_calls_{tag}_s{a.seed}.json")
    calls = fixed_calls("val", 12, seed=a.seed, timing=a.timing)
    calls = calls[:: max(1, len(calls) // a.n)][: a.n]
    rows, corr, agree, ms = [], [], [], []
    for i, c in enumerate(calls):
        if a.phone:   # version "amrnb_20" = AMR-NB codec + noise at 20 dB SNR; "amrnb_clean" = codec only
            wav = np.concatenate([ps.apply(_load(DATA / p), "val", codec="amrnb", key=p,
                                           snr_db=None if v.endswith("clean") else int(v.split("_")[1]))
                                  for p, _, v in c["clips"]]).astype(np.float32)
        else:
            wav = np.concatenate([_load(DATA / p) for p, _, _ in c["clips"]]).astype(np.float32)
        call = Call(det, tagger, phone=not a.phone)      # --phone clips are already telephone audio
        recs = []
        for s in range(0, len(wav), SR // 2):
            recs += call.feed(wav[s:s + SR // 2])
        f = first_distress(c)
        hand = next((r["t"] for r in recs if r.get("latched")), None)
        seconds = [None if not r["speech"] else r["p"] for r in recs]
        if not v1:
            rows.append({"speaker": c["speaker"], "story": c["story"], "handoff_s": hand, "distress_from_s": f,
                         "false": hand is not None and (f is None or hand < f),
                         "audible": f is not None and not heard_calm(c), "p": seconds,
                         "tags": [r.get("tags") for r in recs] if tagger else None,
                         "skipped": [r.get("skipped") for r in recs],
                         "silent_seconds": sum(1 for r in recs if not r["speech"]), "seconds": len(recs)})
            ms += [r["ms"] for r in recs if r["speech"]]
            if i % 24 == 0:
                print(f"call {i}/{len(calls)}", flush=True)
            continue
        # offline readings, same model, clean whole-clip features (as in training)
        clean = dict(c, clips=[(p, st, "clean") for p, st, _ in c["clips"]])
        x, _, _ = load_call(clean)
        off = predict(det.gru, x, "stream", det.dev)
        live_d = {int(r["t"]): r["p"][2] for r in recs if r["speech"]}
        both = [(live_d[t], off[t - 1, 2]) for t in live_d if t - 1 < len(off)]
        if len(both) > 3:
            lv, ov = np.array(both).T
            corr.append(float(np.corrcoef(lv, ov)[0, 1]) if lv.std() > 0 and ov.std() > 0 else np.nan)
            agree.append(float(np.mean((lv > 0.5) == (ov > 0.5))))
        ms += [r["ms"] for r in recs if r["speech"]]
        q = off * np.array([1, 1, det.m])
        off_hand = handoff(q / q.sum(1, keepdims=True))
        rows.append({"speaker": c["speaker"], "story": c["story"], "handoff_s": hand, "distress_from_s": f,
                     "false": hand is not None and (f is None or hand < f),
                     "offline_false": off_hand is not None and (f is None or off_hand < f),
                     "offline_caught": f is not None and off_hand is not None and off_hand >= f,
                     "audible": f is not None and not heard_calm(c),
                     "p": seconds, "silent_seconds": sum(1 for r in recs if not r["speech"]), "seconds": len(recs)})
        if i % 24 == 0:
            print(f"call {i}/{len(calls)}", flush=True)
    false = sum(r["false"] for r in rows)
    aud = [r for r in rows if r["audible"] and not r["false"]]
    caught = sum(r["handoff_s"] is not None for r in aud)
    out = {"engine": det.name, "seed": a.seed, "calls": len(rows), "device": det.dev, "m": det.m}
    if v1:
        off_aud = [r for r in rows if r["audible"] and not r["offline_false"]]
        out["offline_same_calls_clean_features"] = {
            "false_rate": round(sum(r["offline_false"] for r in rows) / len(rows), 3),
            "audible_caught": round(sum(r["offline_caught"] for r in off_aud) / max(len(off_aud), 1), 3)}
    out |= {
           "false_handoffs": false, "false_rate": round(false / len(rows), 3),
           "audible_distress_calls": len(aud), "audible_caught": round(caught / max(len(aud), 1), 3),
           "live_vs_offline_per_second_corr_median (misleading: seconds drift apart over a call)": round(float(np.nanmedian(corr)), 3) if corr else None,
           "live_vs_offline_same_side_of_50pct": round(float(np.mean(agree)), 3) if agree else None,
           "ms_per_update_median": float(np.median(ms)) if ms else None,
           "ms_per_update_p95": float(np.percentile(ms, 95)) if ms else None,
           "silent_seconds_share": round(sum(r["silent_seconds"] for r in rows) / sum(r["seconds"] for r in rows), 3),
           "calls_detail": rows}
    out_path.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "calls_detail"}, indent=1))


if __name__ == "__main__":
    main()
