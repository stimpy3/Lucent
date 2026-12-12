"""Sarvam's hosted speech and language APIs, used by the Talk screen: hear, word the reply, speak.

A paid closed API, so it is declared in the report and never needed: without a key the server falls
back to local Whisper and the fixed lines. It sends the borrower's audio and words off this machine.
The emotion model and the safety latch stay local and never use it.
The key is read from SARVAM_API_KEY (environment, or the .env file at the repository root).
"""
import base64
import hashlib
import io
import json
import os
import urllib.request
import uuid
from pathlib import Path

import numpy as np

SR = 16000
URL = "https://api.sarvam.ai"
CHAT_MODEL = "sarvam-105b-conversations"
STT_MODEL = "saaras:v3"
TTS_MODEL, SPEAKER = "bulbul:v3", "priya"
TIMEOUT_S = 8           # a call cannot wait longer than this: fall back instead
CACHE = Path(__file__).resolve().parent.parent / "data" / "tts_cache"    # git-ignored
CODES = {"hi": "hi-IN", "en": "en-IN"}
ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"


def load_key(env_file=ENV_FILE):
    """The API key, or None."""
    if os.environ.get("SARVAM_API_KEY"):
        return os.environ["SARVAM_API_KEY"]
    if Path(env_file).exists():
        for line in Path(env_file).read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "SARVAM_API_KEY":
                return value.strip().strip("\"'") or None
    return None


class Sarvam:
    name = "Sarvam"

    def __init__(self, key, fallback=None):
        self._key, self.fallback = key, fallback        # fallback: a local recogniser, or None

    def _post(self, path, body, content_type="application/json"):
        req = urllib.request.Request(URL + path, body, {"Content-Type": content_type,
                                                        "api-subscription-key": self._key})
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return json.load(r)

    def text(self, audio, lang="hi"):
        """16 kHz mono float32 -> what was said (same shape as lucent/asr.py)."""
        import soundfile as sf
        if len(audio) < 0.3 * SR:
            return ""
        wav = io.BytesIO()
        sf.write(wav, np.asarray(audio, np.float32), SR, format="WAV", subtype="PCM_16")
        edge = uuid.uuid4().hex
        parts = [f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                 for k, v in (("model", STT_MODEL), ("language_code", CODES[lang]), ("mode", "transcribe"))]
        parts.append(f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="turn.wav"\r\n'
                     f"Content-Type: audio/wav\r\n\r\n".encode() + wav.getvalue() + f"\r\n--{edge}--\r\n".encode())
        try:
            out = self._post("/speech-to-text", b"".join(parts), f"multipart/form-data; boundary={edge}")
            return (out.get("transcript") or "").strip()
        except Exception:  # noqa: BLE001 - no internet or no credits must not end the call
            if self.fallback is None:
                raise
            return self.fallback.text(audio, lang)

    def chat(self, messages):
        body = {"model": CHAT_MODEL, "messages": messages, "temperature": 0.3, "max_tokens": 150}
        out = self._post("/v1/chat/completions", json.dumps(body).encode())
        return (out["choices"][0]["message"]["content"] or "").strip()

    def speech(self, text, lang="hi", keep=False):
        """Text -> WAV bytes. keep: save it and reuse it, so a fixed line is paid for once. Not for the
        model's replies: they are part of the conversation."""
        saved = CACHE / (hashlib.sha1(f"{TTS_MODEL}|{SPEAKER}|{lang}|{text}".encode()).hexdigest() + ".wav")
        if keep and saved.exists():
            return saved.read_bytes()
        body = {"text": text, "target_language_code": CODES[lang], "model": TTS_MODEL, "speaker": SPEAKER}
        out = self._post("/text-to-speech", json.dumps(body).encode())
        wav = base64.b64decode(out["audios"][0])
        if keep:
            CACHE.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(wav)
        return wav
