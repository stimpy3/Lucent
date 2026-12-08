"""Re-score saved live practice calls at other distressed scaling factors m (9 Dec).

Reads a live_calls*.json written by run_live_calls.py (each call keeps its per-second
P(calm, angry, distressed); None = silent second), replays the real CallGuard at each m, and reports
false handoffs and audible distress caught, per half of the validation people (halves() from
tune_latch.py). Operating point = smallest m catching >= 95% of audible distress in BOTH halves,
the same rule as v1 (HOW_IT_WORKS.md section 14, "Operating point").
Caveat: m is picked and scored on the same calls, so the false-handoff rate there is optimistic.
  python -I scripts/rescore_live_calls.py docs/report/live_calls_e2v-large_s0.json
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.latch import CallGuard  # noqa: E402
from lucent.pipeline import MODEL_STATES  # noqa: E402
from tune_latch import halves  # noqa: E402

MS = np.geomspace(1e-4, 20, 54)


def handoff_at(seconds, m):
    g = CallGuard()
    for t, p in enumerate(seconds, 1):
        if p is None:
            continue
        q = np.asarray(p) * np.array([1.0, 1.0, m])
        q = q / q.sum()
        k = int(q.argmax())
        if g.step({"state": MODEL_STATES[k], "confidence": float(q[k]), "audio_ok": True}, None).latched:
            return t
    return None


def score(rows, idx, m):
    false = caught = aud = 0
    for i in idx:
        r = rows[i]
        h = handoff_at(r["p"], m)
        f = r["distress_from_s"]
        is_false = h is not None and (f is None or h < f)
        false += is_false
        if r["audible"] and not is_false:
            aud += 1
            caught += h is not None
    return false / max(len(idx), 1), caught / max(aud, 1)


def main():
    src = Path(sys.argv[1])
    d = json.loads(src.read_text())
    rows = d["calls_detail"]
    ia, ib = halves([{"speaker": r["speaker"]} for r in rows])
    allx = set(range(len(rows)))
    curve = []
    for m in MS:
        fa, ca = score(rows, ia, m)
        fb, cb = score(rows, ib, m)
        fall, call_ = score(rows, allx, m)
        curve.append({"m": round(float(m), 3), "false_rate": round(fall, 3), "caught": round(call_, 3),
                      "caught_A": round(ca, 3), "caught_B": round(cb, 3)})
    ok = [c for c in curve if c["caught_A"] >= 0.95 and c["caught_B"] >= 0.95]
    best = ok[0] if ok else None
    out = {"source": src.name, "engine": d.get("engine"), "calls": len(rows), "operating_point": best,
           "at_m_1": min(curve, key=lambda c: abs(c["m"] - 1)), "curve": curve}
    dst = src.with_name(src.stem + "_rescored.json")
    dst.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "curve"}, indent=1))
    for c in curve[::4]:
        print(c)


if __name__ == "__main__":
    main()
