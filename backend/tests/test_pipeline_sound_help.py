"""A sigh or heavy breathing tips a half-distressed second over; alone it does nothing (13 Dec)."""
import numpy as np
from test_pipeline_warmup import speech

from lucent.pipeline import Call, Detector


class Half(Detector):
    m = 1.0

    def __init__(self, distressed):
        self.p = np.array([0.98 - distressed, 0.02, distressed])

    def infer(self, window, n, hidden):
        return self.p, None, hidden


class Sighs:
    def scores(self, window):
        return {"sigh": 0.5, "breathing": 0.0, "crying": 0.0, "sneeze": 0.0, "sniff": 0.0}

    def heard(self, sc):
        return ["sigh"]


def spoken(distressed, tagger):
    call = Call(Half(distressed), tagger=tagger, phone=False)
    return [r for r in call.feed(speech(4)) if r["speech"]]


def test_a_sigh_tips_raised_distress_over():
    records = spoken(0.4, Sighs())
    assert records[0]["reading"]["state"] == "distressed" and records[0]["sound_helped"] == "sigh"
    assert records[-1]["latched"]


def test_no_sound_or_low_distress_changes_nothing():
    for records in (spoken(0.4, None), spoken(0.2, Sighs())):
        assert all(r["reading"]["state"] == "calm" for r in records) and not records[-1]["latched"]
