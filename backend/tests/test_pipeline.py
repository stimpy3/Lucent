"""The live pipeline, with a stand-in model (no downloads)."""
import numpy as np

from lucent.model import SR, Detector
from lucent.pipeline import Call


def calm_call():
    det = Detector.__new__(Detector)
    det.m = 1.0
    det.infer = lambda window, n_new, hidden: (np.array([0.9, 0.05, 0.05]), None, None)
    return Call(det)


def test_unknown_requested_action_is_ignored_not_fatal():
    record, = calm_call().feed(np.full(SR, 0.2, np.float32), requested="nonsense")
    assert record["action"] == "continue"
    assert record["ladder"]["proposed"] == "nonsense"


def test_each_second_carries_its_tone():
    call = calm_call()
    records = call.feed(tone(0.2, 6), requested="push for payment today")
    assert [r["tone"]["id"] for r in records] == ["calm", "calm", "calm", "calm", "persistent", "persistent"]
    assert records[-1]["tone"]["speed"] == 1.1


def test_faint_noise_after_silence_is_not_speech():
    call = calm_call()
    call.feed(np.zeros(4 * SR, np.float32))          # digital silence: the noise floor drops very low
    faint, = call.feed(np.full(SR, 0.0009, np.float32))   # about -61 dBFS
    voice, = call.feed(np.full(SR, 0.05, np.float32))     # about -26 dBFS
    assert not faint["speech"] and voice["speech"]


def test_trace_shows_every_second_without_changing_the_decision():
    audio = np.full(2 * SR, 0.2, np.float32)
    plain = calm_call().feed(audio)
    traced = calm_call()
    traced.trace = True
    records = traced.feed(audio)
    assert [r["action"] for r in records] == [r["action"] for r in plain]
    assert all("trace" not in r for r in plain)
    last = records[-1]["trace"]
    assert len(last["frames_db"]) == 10 and last["latch"]["recent_bad"] == [False, False]
    assert last["latch"]["distress_heard"] is False     # the screens show this; they do not work it out
    assert last["p_scaled"] == [0.9, 0.05, 0.05]


def tone(amplitude, seconds=1):
    """Voiced for 0.7 s of every second, then a 0.3 s gap."""
    one = np.concatenate([np.full(int(0.7 * SR), amplitude, np.float32), np.zeros(SR - int(0.7 * SR), np.float32)])
    return np.tile(one, seconds)


def voiced_call(readings, **kwargs):
    """A call whose model returns what `readings` holds at that moment: [p, (arousal, valence)]."""
    det = Detector.__new__(Detector)
    det.m = 1.0
    det.infer = lambda window, n_new, hidden: (np.array(readings[0]), readings[1], None)
    return Call(det, **kwargs)


CALM, ANGRY = [0.9, 0.05, 0.05], [0.05, 0.9, 0.05]
PUSH = "push for payment today"


def test_resigned_is_shown_and_blocks_pressure_without_locking():
    readings = [CALM, (0.3, 0.2)]
    call = voiced_call(readings)
    call.feed(tone(0.2, 15))                       # their normal
    readings[1] = (-0.3, -0.2)                     # now flatter and much quieter
    records = call.feed(tone(0.02, 8), requested="push for payment today")
    resigned = [r for r in records if r["brief"]["state"] == "resigned"]
    assert resigned and resigned[0]["reading"]["state"] == "resigned"
    assert not records[-1]["latched"] and records[-1]["action"] != "push for payment today"


def test_a_stressed_borrower_cannot_be_pushed():
    readings = [CALM, (0.0, 0.2)]
    call = voiced_call(readings)
    call.feed(tone(0.2, 15))
    readings[1] = (0.5, -0.2)
    records = call.feed(tone(0.2, 5), requested="push for payment today")
    assert records[-1]["reading"]["state"] == "stressed"
    assert records[-1]["action"] != "push for payment today" and not records[-1]["latched"]


def test_a_short_clipped_patch_is_skipped_but_stops_pressure():
    call = voiced_call([CALM, (0.0, 0.2)])
    assert call.feed(tone(0.2, 5), requested=PUSH)[-1]["action"] == PUSH
    bad = call.feed(tone(1.0, 3), requested=PUSH)
    assert all(r["skipped"] == "poor audio" and not r["speech"] and not r["latched"] for r in bad)
    assert all(PUSH not in r["allowed"] for r in bad)
    after = call.feed(tone(0.2, 1), requested=PUSH)[-1]
    assert after["speech"] and after["action"] != PUSH


def test_a_long_clipped_stretch_goes_to_a_person():
    call = voiced_call([CALM, (0.0, 0.2)])
    records = call.feed(tone(1.0, 10))
    assert not records[-2]["latched"] and records[-1]["latched"] and "poor audio" in records[-1]["reason"]


def test_no_answer_to_a_question_is_shown_not_locked():
    call = voiced_call([CALM, (0.0, 0.2)])
    call.feed(tone(0.2, 4))
    call.asked()
    records = call.feed(np.zeros(12 * SR, np.float32))
    assert records[-1]["red_flag"] == "no_response" and PUSH not in records[-1]["allowed"]
    assert not any(r["latched"] for r in records)


def test_the_crying_flag_is_switched_off():
    call = voiced_call([CALM, (0.0, 0.2)], tagger=CryingTagger([1.0]))
    assert not any(r["latched"] for r in call.feed(tone(0.2, 5)))


def energy_at(x, hz):
    spectrum = np.abs(np.fft.rfft(x))
    return spectrum[int(round(hz * len(x) / SR))]


def test_the_model_hears_a_telephone_line():
    heard = []
    call = calm_call()
    call.det.infer = lambda window, n_new, hidden: (heard.append(window.copy()), (np.array(CALM), None, None))[1]
    t = np.arange(SR) / SR
    audio = (0.2 * np.sin(2 * np.pi * 1000 * t) + 0.2 * np.sin(2 * np.pi * 6000 * t)).astype(np.float32)
    call.feed(audio)
    window, = heard
    assert len(window) == SR
    assert energy_at(window, 6000) < 0.02 * energy_at(window, 1000)       # above the phone band: gone


class CryingTagger:
    """Stand-in sound tagger: crying with the score `holds` says."""

    def __init__(self, holds):
        self.holds = holds

    def scores(self, window):
        return {"crying": self.holds[0], "sneeze": 0.0, "sniff": 0.0}

    def heard(self, scores):
        return []


def test_two_seconds_of_crying_lock_the_call_when_the_flag_is_on(monkeypatch):
    monkeypatch.setattr("lucent.pipeline.CRY_CUT", 0.001)
    holds = [0.0]
    call = voiced_call([CALM, (0.0, 0.2)], tagger=CryingTagger(holds))
    call.feed(tone(0.2, 3))
    holds[0] = 0.2
    first, second = call.feed(tone(0.2, 2))
    assert not first["latched"]
    assert second["latched"] and "crying" in second["reason"]
