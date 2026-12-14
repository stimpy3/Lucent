"""The first spoken seconds of a demo call are read but act on nothing (13 Dec)."""
import numpy as np

from lucent.pipeline import SR, Call, Detector


class Upset(Detector):
    m = 1.0

    def __init__(self):
        pass

    def infer(self, window, n, hidden):
        return np.array([0.05, 0.05, 0.9]), None, hidden


def speech(seconds):
    t = np.arange(int(SR * seconds)) / SR
    wave = 0.2 * np.sin(2 * np.pi * 180 * t) * (1 + np.sin(2 * np.pi * 3 * t)) / 2
    return np.concatenate([np.zeros(SR, np.float32), wave.astype(np.float32)])


def test_distress_cannot_lock_in_the_first_two_spoken_seconds():
    call = Call(Upset(), phone=False, warmup=2)
    records = [r for r in call.feed(speech(7)) if r["speech"]]
    assert [bool(r.get("warming")) for r in records[:3]] == [True, True, False]
    assert not records[3]["latched"] and records[4]["latched"]      # still locks, 3 seconds later
