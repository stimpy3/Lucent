"""Bad-audio detection and the red flags (lucent/flags.py)."""
import numpy as np
import pytest

from lucent.flags import RedFlags, poor_audio

SR = 16000


def speech(amplitude=0.2):
    return amplitude * np.sin(2 * np.pi * 200 * np.arange(SR) / SR).astype(np.float32)


def test_clean_speech_is_fine():
    assert poor_audio(speech()) is None


def test_one_pause_is_fine():
    x = speech()
    x[4000:9000] = 0
    assert poor_audio(x) is None


def test_clipped_audio_is_poor():
    assert poor_audio(np.clip(speech(3.0), -1, 1)) == "clipped"


def test_choppy_audio_with_dropouts_is_poor():
    x = speech()
    for start in (2000, 6000, 10000):
        x[start:start + 480] = 0          # three 30 ms holes, as lost packets leave
    assert poor_audio(x) == "dropouts"


def test_eight_seconds_of_silence_after_a_question_is_a_flag():
    f = RedFlags()
    f.asked()
    assert [f.silence() for _ in range(8)] == [None] * 7 + ["no_response"]


def test_silence_without_a_question_or_after_an_answer_is_not():
    f = RedFlags()
    assert [f.silence() for _ in range(20)] == [None] * 20
    f.asked()
    f.speech("calm", -25)
    assert [f.silence() for _ in range(20)] == [None] * 20


def test_anger_then_much_quieter_calm_is_a_flag():
    f = RedFlags()
    assert [f.speech("angry", -15) for _ in range(3)] == [None] * 3
    assert [f.speech("calm", -27) for _ in range(3)] == [None, None, "sudden_calm"]


def test_calming_down_at_a_normal_volume_is_not():
    f = RedFlags()
    for _ in range(3):
        f.speech("angry", -15)
    assert [f.speech("calm", -19) for _ in range(6)] == [None] * 6


@pytest.mark.parametrize("quieter_db, flag", [(4.9, None), (5.0, "sudden_calm"), (6.0, "sudden_calm")])
def test_how_much_quieter_counts_as_sudden_calm(quieter_db, flag):
    f = RedFlags()
    for _ in range(3):
        f.speech("angry", -15.0)
    assert [f.speech("calm", -15.0 - quieter_db) for _ in range(3)][-1] == flag


def test_one_loud_second_is_not_anger_enough():
    f = RedFlags()
    f.speech("angry", -15)
    assert [f.speech("calm", -30) for _ in range(4)] == [None] * 4
