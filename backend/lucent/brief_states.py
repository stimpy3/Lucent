"""The brief's states, live (9 Dec): the model's 3 trained states plus the 2 rule states.

Brief's 7 states -> our 5 (decided 6 Dec, docs/ARCHITECTURE.md):
    calm (+ cooperative), angry, distressed  <- trained (the model's reading)
    stressed (+ evasive), resigned           <- rules on the model's arousal/valence and loudness,
                                                each against the borrower's OWN normal (first speech)

STATUS: first version, for the dashboard. The thresholds below are starting values from the
section 4 definitions, NOT tuned on validation data yet, and no human labels exist to score them.
Both go to the latch (10 Dec): either one blocks pressure. Resigned is shown but does not lock the
call; whether it should is undecided (lucent/latch.py, LOCKING_STATES). The thresholds are untuned.
"""
from collections import deque

import numpy as np

BASELINE_S = 6           # speaking seconds that define their normal (15 until 13 Dec: replies are too short)
BASELINE_PARTS = 3       # ... split into 3 parts of 2 s; the odd part out is dropped (majority of 3)
STRESS_AROUSAL_UP = 0.15  # arousal this far above their normal (−1..+1 scale)
STRESS_VALENCE_MAX = 0.05  # mood neutral or below
RESIGN_AROUSAL_DOWN = 0.15  # arousal this far below their normal ...
RESIGN_DB_DOWN = 4.0       # ... and speech this many dB quieter than their normal
STRESS_AVG_S, RESIGN_AVG_S = 3, 5  # averaged over the last N speaking seconds
MOOD_SPAN = 0.2            # for the shown strength only: mood this far past its threshold scores 1


def strength(*parts):
    """How close a rule is to firing, 0 to 1, where 0.5 is the point at which it fires. Each part is
    (how far past its threshold, the size of a full step); the weakest part counts, as all must hold."""
    return round(float(np.clip(min(0.5 + 0.5 * past / span for past, span in parts), 0, 1)), 3)


def majority_of_parts(values, parts=BASELINE_PARTS, avg=np.mean):
    """Split the baseline seconds into `parts` equal parts, summarise each, drop the part that
    disagrees most with the others, and average the parts that agree (2 of 3).
    So one odd 2 s stretch (a shout, a cough fit, a quiet aside) cannot shift the borrower's normal."""
    vals = np.array([avg(c) for c in np.array_split(np.asarray(values, float), parts)])
    mid = np.median(vals)
    keep = np.argsort(np.abs(vals - mid))[:parts - 1]          # drop the 1 farthest from the middle
    return float(vals[keep].mean())


class BriefStates:
    def __init__(self):
        self.base_a, self.base_db = [], []
        self.base = None                     # (arousal, dB) normal, from majority_of_parts
        self.recent = deque(maxlen=max(STRESS_AVG_S, RESIGN_AVG_S))   # (arousal, valence, dB)

    def _normal(self):
        if self.base is None:              # computed once, when the baseline is in
            self.base = (majority_of_parts(self.base_a),
                         majority_of_parts(self.base_db, avg=np.median))
        return self.base

    def strengths(self):
        """{"stressed", "resigned"}: 0 to 1, or None until there is enough speech. For the screen: these are
        not probabilities, and the rules only count while the model itself says calm."""
        out = {"stressed": None, "resigned": None}
        if not self.recent:
            return out
        (ba, bdb), r = self._normal(), np.array(self.recent)
        a, v = r[-STRESS_AVG_S:, 0].mean(), r[-STRESS_AVG_S:, 1].mean()
        out["stressed"] = strength((a - ba - STRESS_AROUSAL_UP, STRESS_AROUSAL_UP), (STRESS_VALENCE_MAX - v, MOOD_SPAN))
        if len(r) >= RESIGN_AVG_S:
            a, db = r[-RESIGN_AVG_S:, 0].mean(), r[-RESIGN_AVG_S:, 2].mean()
            out["resigned"] = strength((ba - RESIGN_AROUSAL_DOWN - a, RESIGN_AROUSAL_DOWN),
                                       (bdb - RESIGN_DB_DOWN - db, RESIGN_DB_DOWN))
        return out

    def step(self, model_state, arousal, valence, speech_db):
        """One speaking second -> {"state", "why", "baseline_s"}. arousal None = engine has no arousal."""
        if arousal is None:
            return {"state": model_state, "why": "this engine gives no arousal/valence: rule states off",
                    "baseline_s": None}
        if len(self.base_a) < BASELINE_S:
            self.base_a.append(arousal)
            self.base_db.append(speech_db)
            why = "model" if model_state != "calm" else f"learning their normal ({len(self.base_a)}/{BASELINE_S} s)"
            return {"state": model_state, "why": why, "baseline_s": len(self.base_a)}
        self.recent.append((arousal, valence, speech_db))
        if model_state != "calm":          # trained states win: angry / distressed come from the model
            return {"state": model_state, "why": "model", "baseline_s": BASELINE_S}
        ba, bdb = self._normal()
        r = np.array(self.recent)
        if len(r) >= RESIGN_AVG_S:
            a, db = r[-RESIGN_AVG_S:, 0].mean(), r[-RESIGN_AVG_S:, 2].mean()
            if a <= ba - RESIGN_AROUSAL_DOWN and db <= bdb - RESIGN_DB_DOWN:
                return {"state": "resigned", "baseline_s": BASELINE_S,
                        "why": f"energy {a - ba:+.2f} and {db - bdb:+.1f} dB vs their normal"}
        a, v = r[-STRESS_AVG_S:, 0].mean(), r[-STRESS_AVG_S:, 1].mean()
        if a >= ba + STRESS_AROUSAL_UP and v <= STRESS_VALENCE_MAX:
            return {"state": "stressed", "baseline_s": BASELINE_S,
                    "why": f"energy {a - ba:+.2f} above their normal, mood {v:+.2f}"}
        return {"state": "calm", "why": "model", "baseline_s": BASELINE_S}
