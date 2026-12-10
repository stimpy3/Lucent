"""Make clean clips sound like a phone call: background noise + phone line.

Order (as in a real call): background noise reaches the microphone -> phone band (300-3400 Hz,
8 kHz) -> phone codec -> back to 16 kHz for the model.

Codecs:
  g711  - landline (G.711 mu-law, 64 kbit/s)
  amrnb - mobile (AMR-NB via ffmpeg, 4.75-12.2 kbit/s; lower = worse)
  none  - phone band only

Noise: MUSAN noise files, taken only from the SAME split as the clip (data/splits.csv), so test
clips get noise the model never heard. SNR in dB: 20 = a little noise, 10 = a lot. None = no noise.

Test conditions are fixed per clip (seeded by the clip path), so every run scores the same audio.

Library use:
    from phone_sim import PhoneSim
    ps = PhoneSim()
    y = ps.apply(x, split="test", codec="amrnb", snr_db=10, key="crema-d/AudioWAV/1001_DFA_ANG_XX.wav")
CLI (one file, to listen):
    python -I scripts/phone_sim.py IN.wav OUT.wav --split test --codec amrnb --snr 10
Self-test:
    python -I scripts/phone_sim.py --selftest
"""
import argparse
import csv
import hashlib
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt


def resample(x, sr_from, sr_to):
    """Polyphase resampling with scipy (soxr is blocked by Windows Smart App Control)."""
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(int(sr_from), int(sr_to))
    return resample_poly(x, int(sr_to) // g, int(sr_from) // g).astype("float32")

DATA = Path(__file__).resolve().parent.parent / "data"
SR = 16000
PHONE_SR = 8000
AMR_RATES = ["4.75k", "5.15k", "5.9k", "6.7k", "7.4k", "7.95k", "10.2k", "12.2k"]
_BAND = butter(4, [300, 3400], btype="bandpass", fs=PHONE_SR, output="sos")


def _rng(key, salt=""):
    h = hashlib.md5(f"{key}|{salt}".encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def _mulaw(x, mu=255):
    """G.711 mu-law: compress, quantise to 8 bits, expand."""
    x = np.clip(x, -1, 1)
    y = np.sign(x) * np.log1p(mu * np.abs(x)) / np.log1p(mu)
    y = np.round((y + 1) / 2 * mu) / mu * 2 - 1
    return np.sign(y) * ((1 + mu) ** np.abs(y) - 1) / mu


def _amrnb(x, rate):
    """Encode and decode with AMR-NB through ffmpeg (8 kHz mono float in, float out)."""
    enc = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(PHONE_SR), "-ac", "1", "-i", "-",
         "-c:a", "libopencore_amrnb", "-b:a", rate, "-f", "amr", "-"],
        input=np.clip(x, -1, 1).astype("<f4").tobytes(), capture_output=True, check=True).stdout
    dec = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "amr", "-i", "-", "-f", "f32le", "-ar", str(PHONE_SR), "-ac", "1", "-"],
        input=enc, capture_output=True, check=True).stdout
    y = np.frombuffer(dec, "<f4").astype(np.float32)
    y = np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]
    return y


def _band(x):
    """16 kHz audio -> what reaches a phone codec: 8 kHz, 300-3400 Hz, levelled so it does not clip."""
    y = sosfilt(_BAND, resample(x, SR, PHONE_SR)).astype(np.float32)
    return y / (np.max(np.abs(y)) + 1e-9) * 0.9


def phone_line(x):
    """A landline call (G.711 mu-law, no added noise, no ffmpeg): 16 kHz in, 16 kHz out."""
    return resample(_mulaw(_band(x)).astype(np.float32), PHONE_SR, SR).astype(np.float32)


def _load(path):
    x, sr = sf.read(path, dtype="float32", always_2d=False)
    if x.ndim > 1:
        x = x.mean(axis=1)
    return resample(x, sr, SR) if sr != SR else x


class PhoneSim:
    def __init__(self, splits_csv=DATA / "splits.csv"):
        self.noise = {"train": [], "val": [], "test": []}
        for r in csv.DictReader(open(splits_csv, encoding="utf-8")):
            if r["dataset"] == "musan":
                self.noise[r["split"]].append(DATA / r["path"])
        self._cache = {}

    def _noise(self, split, n, rng):
        f = self.noise[split][rng.integers(len(self.noise[split]))]
        if f not in self._cache:
            if len(self._cache) > 200:
                self._cache.clear()
            self._cache[f] = _load(f)
        z = self._cache[f]
        if len(z) < n:
            z = np.tile(z, n // max(len(z), 1) + 1)
        start = rng.integers(len(z) - n + 1)
        return z[start:start + n]

    def apply(self, x, split, codec="g711", snr_db=None, key=None, amr_rate=None):
        """x: float32 mono at 16 kHz. key: clip id for fixed (repeatable) noise and AMR rate;
        omit it in training to get fresh randomness each time."""
        rng = _rng(key, f"{codec}{snr_db}") if key else np.random.default_rng()
        x = x.astype(np.float32)
        if snr_db is not None:
            z = self._noise(split, len(x), rng)
            ps, pn = np.mean(x ** 2) + 1e-12, np.mean(z ** 2) + 1e-12
            x = x + z * np.sqrt(ps / (pn * 10 ** (snr_db / 10)))
        y = _band(x)
        if codec == "g711":
            y = _mulaw(y)
        elif codec == "amrnb":
            y = _amrnb(y, amr_rate or AMR_RATES[rng.integers(len(AMR_RATES))])
        elif codec != "none":
            raise ValueError(codec)
        return resample(y.astype(np.float32), PHONE_SR, SR).astype(np.float32)

    def apply_file(self, path, split, **kw):
        return self.apply(_load(path), split, key=str(path), **kw)


def selftest():
    ps = PhoneSim()
    print("noise files per split:", {k: len(v) for k, v in ps.noise.items()})
    rows = [r for r in csv.DictReader(open(DATA / "splits.csv", encoding="utf-8"))
            if r["dataset"] in ("maserc", "subesco") and r["split"] == "test"][:20]
    x = _load(DATA / rows[0]["path"])
    # 1) noise level matches the SNR asked for
    for snr in (20, 10):
        rng = _rng("t", snr)
        z = ps._noise("test", len(x), rng)
        ps_, pn = np.mean(x ** 2), np.mean(z ** 2)
        z = z * np.sqrt(ps_ / (pn * 10 ** (snr / 10)))
        print(f"SNR asked {snr} dB -> got {10 * np.log10(ps_ / np.mean(z ** 2)):.2f} dB")
    # 2) same key -> same audio (fixed test conditions)
    a = ps.apply(x, "test", "amrnb", 10, key="k")
    b = ps.apply(x, "test", "amrnb", 10, key="k")
    print("repeatable:", np.allclose(a, b))
    # 3) energy above 3.4 kHz is removed
    for codec in ("g711", "amrnb"):
        y = ps.apply(x, "test", codec, None, key="k")
        f = np.abs(np.fft.rfft(y)) ** 2
        hz = np.fft.rfftfreq(len(y), 1 / SR)
        print(f"{codec}: share of energy above 4 kHz = {f[hz > 4000].sum() / f.sum():.5f}")
    # 4) speed per clip
    for codec in ("g711", "amrnb"):
        t = time.time()
        for r in rows:
            ps.apply_file(DATA / r["path"], "test", codec=codec, snr_db=10)
        print(f"{codec}: {(time.time() - t) / len(rows) * 1000:.0f} ms per clip (incl. loading)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--split", default="test")
    ap.add_argument("--codec", default="amrnb", choices=["g711", "amrnb", "none"])
    ap.add_argument("--snr", type=float, default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    y = PhoneSim().apply_file(Path(a.inp), a.split, codec=a.codec, snr_db=a.snr)
    sf.write(a.out, y, SR, subtype="PCM_16")


if __name__ == "__main__":
    main()
