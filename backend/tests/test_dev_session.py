"""The dev page's session on the demo server (scripts/lucent_demo.py), with a stand-in model."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from lucent_demo import DevSession  # noqa: E402

from lucent.pipeline import SR, Detector  # noqa: E402


def session():
    det = Detector.__new__(Detector)
    det.m, det.name, det.dev = 1.0, "stand-in", "cpu"
    det.infer = lambda window, n_new, hidden: (np.array([0.9, 0.05, 0.05]), None, None)
    return DevSession(det)


def second(amplitude):
    t = np.arange(int(0.7 * SR)) / SR
    voiced = amplitude * np.sin(2 * np.pi * 300 * t)
    return np.concatenate([voiced, np.zeros(SR - len(voiced))]).astype("<f4").tobytes()


def test_a_vulnerable_session_is_never_pushed():
    s = session()
    s.start(pushy=True, vulnerable=True)
    records = [r for _ in range(6) for r in s.feed(second(0.2))["records"]]
    assert all(r["action"] != "push for payment today" for r in records)


def test_no_answer_after_a_line_hands_off():
    s = session()
    s.start()
    s.feed(second(0.2))
    s.asked()
    quiet = np.zeros(SR, "<f4").tobytes()
    records = [r for _ in range(9) for r in s.feed(quiet)["records"]]
    assert records[-1]["latched"]


def test_a_line_needs_a_session():
    with pytest.raises(ValueError):
        session().asked()
