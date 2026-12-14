"""Checks on the audio and on how the call is going, beside the model's reading.

Everything here is a plain rule with a starting threshold, not tuned on data.
"""
import numpy as np

SR = 16000
CLIP_LEVEL = 0.99       # a sample this close to full scale counts as clipped ...
CLIP_SHARE = 0.01       # ... and this share of a second makes it poor
HOLE_S = 0.02           # a run of exact zeros this long is a hole ...
HOLES = 3               # ... and this many separate holes in a second is a dropping line (one is a pause)
NO_RESPONSE_S = 8       # silent seconds after a question before it is a red flag
ANGRY_RUN = 3           # angry speaking seconds in a row, then ...
CALM_RUN = 3            # ... this many calm ones, straight after, ...
DROP_DB = 5.0           # ... each this much quieter than the anger: sudden calm


def poor_audio(second):
    """Why this second of raw audio cannot be trusted, or None."""
    x = np.asarray(second)
    if not len(x):
        return None
    if np.mean(np.abs(x) >= CLIP_LEVEL) > CLIP_SHARE:
        return "clipped"
    zero = np.concatenate([[0], (x == 0).astype(np.int8), [0]])
    edges = np.flatnonzero(np.diff(zero))
    lengths = edges[1::2] - edges[::2]
    # Holes at the very start or end are how a second of speech meets silence, so only inner ones count.
    inner = (edges[::2] > 0) & (edges[1::2] < len(x))
    if np.sum((lengths >= HOLE_S * SR) & inner) >= HOLES:
        return "dropouts"
    return None


class RedFlags:
    """One per call. Silence counts only after the agent has asked something (`asked`)."""

    def __init__(self):
        self.waiting = None                 # silent seconds since the question, or None
        self.angry, self.calm = [], 0       # loudness of the angry run; quiet calm seconds after it

    def asked(self):
        self.waiting = 0

    def silence(self):
        """One silent second -> "no_response" or None."""
        if self.waiting is None:
            return None
        self.waiting += 1
        return "no_response" if self.waiting >= NO_RESPONSE_S else None

    def speech(self, model_state, speech_db):
        """One speaking second -> "sudden_calm" or None."""
        self.waiting = None
        if model_state == "angry":
            if self.calm:                    # anger again: start over
                self.angry, self.calm = [], 0
            self.angry.append(speech_db)
            return None
        if len(self.angry) >= ANGRY_RUN and model_state == "calm" and speech_db <= np.mean(self.angry) - DROP_DB:
            self.calm += 1
            return "sudden_calm" if self.calm >= CALM_RUN else None
        self.angry, self.calm = [], 0
        return None
