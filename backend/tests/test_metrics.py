"""Metrics and the evaluation script, on made-up clips (the datasets are not in git)."""
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from evaluate import table  # noqa: E402

from lucent.metrics import ccc, recall_at_false_alarm, uar  # noqa: E402
from lucent.pipeline import SR, Call, Detector, live_features  # noqa: E402


def test_ccc():
    assert ccc([1, 2, 3], [1, 2, 3]) == pytest.approx(1)
    assert ccc([1, 2, 3], [3, 2, 1]) == pytest.approx(-1)
    assert ccc([1, 2, 3], [2, 3, 4]) < 1          # a constant offset counts against it


def test_uar_weighs_each_class_equally():
    assert uar([0, 0, 0, 1], [0, 0, 0, 0]) == 0.5


def test_recall_at_a_false_alarm_rate():
    positive = [1, 1] + [0] * 20
    score = [0.9, 0.2] + [0.5] + [0.1] * 19
    assert recall_at_false_alarm(positive, score, 0.05)[0] == 1.0      # 1 of 20 negatives may be flagged
    assert recall_at_false_alarm(positive, score, 0.0)[0] == 0.5


def stand_in():
    """Hears high-pitched clips as distressed, low ones as calm (the phone line evens out loudness)."""
    def infer(window, n_new, hidden):
        high = np.abs(np.fft.rfft(window)).argmax() * SR / len(window) > 1000
        return np.array([0.1, 0.1, 0.8] if high else [0.8, 0.1, 0.1]), None, None

    det = Detector.__new__(Detector)
    det.m, det.name, det.dev, det.infer = 1.0, "stand-in", "cpu", infer
    return det


def clip(hz, seconds=2):
    t = np.arange(seconds * SR) / SR
    return (0.3 * np.sin(2 * np.pi * hz * t) * (t % 1 < 0.7)).astype(np.float32)


def test_the_results_table_on_made_up_clips(tmp_path):
    rows = ["dataset,path,speaker,gender,split,state,emotion"]
    for i, (state, hz) in enumerate([("calm", 500), ("distressed", 2000)] * 2):
        sf.write(tmp_path / f"{i}.wav", clip(hz), SR)
        rows.append(f"made-up,{i}.wav,{i},{'f' if i < 2 else 'm'},val,{state},x")
    (tmp_path / "splits.csv").write_text("\n".join(rows), encoding="utf-8")
    r = table(stand_in(), tmp_path, "val")
    assert r["overall"]["uar"] == 1.0 and r["overall"]["distress_recall_at_5pct_false_alarm"] == 1.0
    assert set(r["by_gender"]) == {"f", "m"}
    assert r["matched_text_vs_text_only"] == r["by_age_band"] == "not attempted"
    assert r["latency_ms"]["updates"] == 8


def test_training_features_are_cut_as_the_live_system_cuts_them():
    """The same windows, in the same order, as a live call gives the model: phone line, last 3 s, silence skipped."""
    def frames(window):         # 50 frames per second, 3 layers, 1 number: the window's mean loudness
        n = len(window) // (SR // 50)
        return __import__("torch").full((n, 3, 1), float(np.abs(window).mean()))

    x = np.concatenate([clip(500), np.zeros(SR, np.float32), clip(2000)])
    got = live_features(frames, x)
    seen = []
    det = stand_in()
    det.infer = lambda w, n, h: seen.append(float(np.abs(w).mean())) or (np.array([0.8, 0.1, 0.1]), None, None)
    Call(det).feed(x)
    assert got.shape == (len(seen) * 10, 3, 1) and len(seen) == 4        # the silent second is left out
    np.testing.assert_allclose(got[::10, 0, 0], seen, rtol=1e-6)
