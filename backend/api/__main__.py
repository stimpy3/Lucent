"""Run the backend, from backend/:

    python -m api --engine e2v-base --cpu          # dev page, talk screen and desk (upload a file there)
    python -m api --engine e2v-gru --m 0.4 --mic   # the desk's live line from this machine's microphone
"""
import argparse
import logging
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from api.app import create_app, decode  # noqa: E402
from api.sessions import PUSH  # noqa: E402
from lucent import store  # noqa: E402
from lucent.asr import make_recognizer  # noqa: E402
from lucent.groq import Groq  # noqa: E402
from lucent.pipeline import make_detector, make_tagger  # noqa: E402
from lucent.sarvam import Sarvam, load_key  # noqa: E402


def main():
    ap = argparse.ArgumentParser(prog="python -m api")
    ap.add_argument("--engine", choices=["v1", "e2v-base", "e2v-large", "e2v-gru", "e2v-clip"], default="e2v-base")
    ap.add_argument("--model", default="calls_e2v_s42", help="for --engine e2v-gru: folder in models/")
    ap.add_argument("--m", type=float, help="distressed scaling factor; each engine has a default")
    ap.add_argument("--asr", choices=["small", "base", "none"], default="small", help="speech recognition for Ava")
    ap.add_argument("--offline", action="store_true", help="do not use Sarvam: local Whisper and the fixed lines")
    ap.add_argument("--cpu", action="store_true", help="run on the CPU (the brief's latency target)")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--file", help="audio file for the desk's live line")
    src.add_argument("--mic", action="store_true", help="live line from this machine's microphone")
    ap.add_argument("--pushy-bot", action="store_true", help="live line: a bot script that keeps asking for payment")
    ap.add_argument("--save-audio", action="store_true", help="keep microphone audio in data/runs/ (off by default)")
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 only inside a container")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    wav = decode(Path(a.file).read_bytes(), str(Path(a.file).resolve())) if a.file else None
    dev = "cpu" if a.cpu else None
    print("loading the model ...", flush=True)
    det = make_detector(a.engine, a.model, dev)
    if a.m is not None:
        det.m = a.m
    tagger = make_tagger(dev)
    print("sound tagger on (sound tags; crying add-on on if models/cry_addon/ is there)" if tagger else "no tagger weights: no sound tags", flush=True)
    recognizer = make_recognizer(a.asr, dev)
    key = None if a.offline else load_key()
    voice = Sarvam(key, fallback=recognizer) if key else None
    recognizer = voice or recognizer
    groq_key = None if a.offline else load_key(name="GROQ_API_KEY")
    judge = Groq(groq_key, fallback=voice) if groq_key else None
    print("Ava: Sarvam hears, words and speaks (audio and words leave this machine)" if voice
          else "Ava: fixed lines", flush=True)
    if judge:
        print("replies are read by Groq (words leave this machine)", flush=True)
    print(f"speech recognition: {recognizer.name}" if recognizer else "speech recognition off: Ava cannot hear words",
          flush=True)
    db = store.Store() if store.psycopg else None       # decided once: a stopped database must not slow a call
    if db and db.ready():
        db.seed_borrowers()
    else:
        db = None
    print("saving calls and tickets: on" if db else
          "saving calls and tickets: off (pip install psycopg[binary], docker compose up -d db, restart)", flush=True)
    app = create_app(det, tagger, wav=wav, mic=a.mic, requested=PUSH if a.pushy_bot else None, save_audio=a.save_audio,
                     recognizer=recognizer, voice=voice, judge=judge, db=db)
    print(f"API on http://{a.host}:{a.port} (engine: {det.name}, device: {det.dev}). Ctrl+C to stop.", flush=True)
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
