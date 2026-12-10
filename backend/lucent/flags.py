"""Checks on the audio and on how the call is going, beside the model's reading.

Everything here is a plain rule with a starting threshold, not tuned on data.
"""
import numpy as np

SR = 16000
CLIP_LEVEL = 0.99       # a sample this close to full scale counts as clipped ...
CLIP_SHARE = 0.01       # ... and this share of a second makes it poor
HOLE_S = 0.02           # a run of exact zeros this long is a hole ...
HOLES = 3               # ... and this many separate holes in a second is a dropping line (one is a pause)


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
