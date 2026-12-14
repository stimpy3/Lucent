"""Kokoro as a small server, run by phone/__main__.py with the python of ../.venv-tts (Kokoro lives in its own
environment so it cannot disturb the model's packages). Offline: the model is already downloaded.

Protocol: one JSON line in {"text", "speed"}; out, 4 bytes (big-endian) of length and that many bytes of 16-bit,
24 kHz audio. "ready\\n" is printed once the model is loaded. Anything else goes to stderr.
"""
import json
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")
out = sys.stdout.buffer
sys.stdout = sys.stderr                       # a library that prints must not break the protocol

import numpy as np
from kokoro import KPipeline

voice = sys.argv[1] if len(sys.argv) > 1 else "af_heart"
pipeline = KPipeline(lang_code=voice[0], repo_id="hexgrad/Kokoro-82M")


def render(text, speed):
    parts = [np.asarray(audio) for _, _, audio in pipeline(text, voice=voice, speed=speed)]
    audio = np.concatenate(parts) if parts else np.zeros(0, np.float32)
    return (np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes()


render("Hello.", 1.0)                         # the first run is slow: have it now
out.write(b"ready\n")
out.flush()
for line in sys.stdin:
    ask = json.loads(line)
    data = render(ask["text"], float(ask["speed"]))
    out.write(len(data).to_bytes(4, "big") + data)
    out.flush()
