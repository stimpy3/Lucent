"""The brief's states, live (9 Dec): the model's 3 trained states plus the 2 rule states.

Brief's 7 states -> our 5 (decided 6 Dec, HOW_IT_WORKS.md section 4):
    calm (+ cooperative), angry, distressed  <- trained (the model's reading)
    stressed (+ evasive), resigned           <- rules on the model's arousal/valence and loudness,
                                                each against the borrower's OWN normal (first speech)

STATUS: first version, for the dashboard. The thresholds below are starting values from the
section 4 definitions, NOT tuned on validation data yet, and no human labels exist to score them.
Resigned is shown but does not close the latch yet (planned: it latches like distress, once its
thresholds are set on validation calls), so it cannot change any measured false-handoff number.
"""
from collections import deque

import numpy as np

BASELINE_S = 15          # speaking seconds that define the borrower's own normal
BASELINE_PARTS = 3       # ... split into 3 parts of 5 s; the odd part out is dropped (majority of 3)
STRESS_AROUSAL_UP = 0.15  # arousal this far above their normal (−1..+1 scale)
STRESS_VALENCE_MAX = 0.05  # mood neutral or below
RESIGN_AROUSAL_DOWN = 0.15  # arousal this far below their normal ...
RESIGN_DB_DOWN = 4.0       # ... and speech this many dB quieter than their normal
STRESS_AVG_S, RESIGN_AVG_S = 3, 5  # averaged over the last N speaking seconds

BRIEF_NAMES = {"calm": "Calm / cooperative", "stressed": "Stressed / evasive", "angry": "Angry",
               "distressed": "Distressed", "resigned": "Resigned"}


def majority_of_parts(values, parts=BASELINE_PARTS, avg=np.mean):
    """Split the baseline seconds into `parts` equal parts, summarise each, drop the part that
    disagrees most with the others, and average the parts that agree (2 of 3).
    So one odd 5 s stretch (a shout, a cough fit, a quiet aside) cannot shift the borrower's normal."""
    vals = np.array([avg(c) for c in np.array_split(np.asarray(values, float), parts)])
    mid = np.median(vals)
    keep = np.argsort(np.abs(vals - mid))[:parts - 1]          # drop the 1 farthest from the middle
    return float(vals[keep].mean()), [round(float(v), 3) for v in vals]


class BriefStates:
    def __init__(self):
        self.base_a, self.base_db = [], []
        self.base = None                     # (arousal, dB) normal, from majority_of_parts
        self.recent = deque(maxlen=max(STRESS_AVG_S, RESIGN_AVG_S))   # (arousal, valence, dB)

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
        if self.base is None:              # computed once, when the 15 s are in
            self.base = (majority_of_parts(self.base_a)[0],
                         majority_of_parts(self.base_db, avg=np.median)[0])
        ba, bdb = self.base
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
