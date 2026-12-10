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
    assert last["p_scaled"] == [0.9, 0.05, 0.05]
