"""Run the backend, from backend/:

    python -m api                        # emotion2vec+ large and our GRU
    python -m api --engine e2v-base      # without our weights: no stressed or resigned
"""
import argparse

import numpy as np
import uvicorn

from api.app import create_app
from api.ava import Ava
from lucent import llm
from lucent.asr import make_recognizer
from lucent.groq import Groq
from lucent.model import ENGINES, SR, make_detector
from lucent.pipeline import make_tagger
from lucent.sarvam import Sarvam, load_key
from lucent.store import Store

HOST, PORT = "127.0.0.1", 8765


def main():
    ap = argparse.ArgumentParser(prog="python -m api")
    ap.add_argument("--engine", choices=list(ENGINES), default="e2v-gru")
    ap.add_argument("--asr", choices=["base", "small"], default="base", help="Whisper size")
    ap.add_argument("--cpu", action="store_true", help="Force CPU even when CUDA is available")
    ap.add_argument("--offline", action="store_true", help="do not use Sarvam: the English Ava on Ollama")
    a = ap.parse_args()

    device = "cpu" if a.cpu else None
    print("loading the models ...", flush=True)
    det, tagger, recognizer = make_detector(a.engine, device), make_tagger(device), make_recognizer(a.asr, device)
    det.infer(np.zeros(3 * SR, np.float32), SR, None)       # the first run is slow: have it now
    key = None if a.offline else load_key()
    groq = None if a.offline else load_key(name="GROQ_API_KEY")
    voice = Sarvam(key, fallback=recognizer) if key else None     # Whisper hears if Sarvam cannot
    spare = Groq(groq) if groq else None
    local = None if load_key(name="LUCENT_OLLAMA") == "0" else llm.Local()
    ava = voice and Ava(voice, spare, spare, local)                 # Groq reads the replies first, as before
    use_local = not ava or local is not None
    problem, store = llm.warm() if use_local else "off (LUCENT_OLLAMA=0)", Store()
    print(f"emotion: {det.name} on {det.dev}")
    print(f"sound tagger: {'on' if tagger else 'off, no weights'}")
    print(f"hearing words: {recognizer.name if recognizer else f'off, run python -m lucent.asr {a.asr}'}")
    order = " > ".join(["Sarvam"] + (["Groq"] if spare else []) + (["Ollama"] if local else [])) if ava else "Ollama"
    print(f"replies: {order}; Ollama: {problem or llm.MODEL}")
    print("calls: Hindi and English through Sarvam (audio and words leave this machine)" if ava
          else "calls: English, offline (no SARVAM_API_KEY)")
    print(f"saving calls and tickets: {'on' if store.ready() else 'off until you run docker compose up -d'}")
    store.seed_borrowers()
    store.sample_tickets()
    print(f"API on http://{HOST}:{PORT}. Ctrl+C to stop.", flush=True)
    uvicorn.run(create_app(det, tagger, recognizer, store, ava), host=HOST, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
