"""The live pipeline, with a stand-in model (no downloads)."""
import numpy as np

from lucent.pipeline import SR, Call, Detector


def calm_call():
    det = Detector.__new__(Detector)
    det.m = 1.0
    det.infer = lambda window, n_new, hidden: (np.array([0.9, 0.05, 0.05]), None, None)
    return Call(det)


def test_unknown_requested_action_is_ignored_not_fatal():
    record, = calm_call().feed(np.full(SR, 0.2, np.float32), requested="nonsense")
    assert record["action"] == "continue"
    assert record["ladder"]["proposed"] == "nonsense"
