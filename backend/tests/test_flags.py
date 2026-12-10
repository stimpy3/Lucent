"""Bad-audio detection and the red flags (lucent/flags.py)."""
import numpy as np

from lucent.flags import poor_audio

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
