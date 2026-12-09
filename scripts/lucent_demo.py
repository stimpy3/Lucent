"""Lucent live demo (8 Dec): audio in, action out, on a local web page.

    python -I scripts/lucent_demo.py --file path/to/call.wav     # plays the file and streams it in real time
    python -I scripts/lucent_demo.py --mic                       # live microphone (needs: pip install sounddevice)
    then open http://localhost:8765 and press Start.  --cpu forces the laptop CPU (the brief's latency target).

Every second the page shows: the borrower's state, arousal and valence (-1..+1), the distressed reading,
the action the safety latch allows, greyed-out escalation once distress is detected, one state per turn,
and the processing time per update. The model is a black box here (lucent/pipeline.py); every action
comes from CallGuard (lucent/latch.py). Each run's timeline is saved in data/runs/ (git-ignored).
Demo rules (PLAN.md Part 2): never play BhavVani, OMG-Emotion, Nonspeech7k or EmoTa audio; refused below.
Only the local machine can open the page (127.0.0.1).
"""
import argparse
import json
import queue
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.pipeline import SR, Call, Detector, E2VDetector, E2VGruDetector  # noqa: E402

NEVER_PLAY = ("bhavvani", "omg", "nonspeech7k", "emota")
CHUNK_S = 0.25
RUNS = ROOT / "data" / "runs"


def refuse_restricted(path):
    low = str(Path(path).resolve()).lower().replace("\\", "/")
    if "/data/" in low and any(f"/{n}" in low for n in NEVER_PLAY):
        sys.exit(f"Refused: {path} is from a dataset that must never be played (PLAN.md Part 2).")


class Hub:
    """Fans records out to every open page (server-sent events)."""

    def __init__(self):
        self.clients, self.lock = [], threading.Lock()

    def add(self):
        q = queue.Queue()
        with self.lock:
            self.clients.append(q)
        return q

    def drop(self, q):
        with self.lock:
            if q in self.clients:
                self.clients.remove(q)

    def send(self, msg):
        with self.lock:
            for q in self.clients:
                q.put(msg)


class Runner:
    def __init__(self, det, hub, wav=None, mic=False, requested=None):
        self.det, self.hub, self.wav, self.mic = det, hub, wav, mic
        self.requested = requested   # what the (simulated) bot script asks for every second
        self.tagger = None           # lucent/tagger.py SoundTagger when --tags
        self.thread, self.stop = None, threading.Event()

    def end(self):
        if self.thread and self.thread.is_alive():
            self.stop.set()
            self.thread.join()

    def start(self):
        if self.thread and self.thread.is_alive():
            self.stop.set()
            self.thread.join()
        self.stop.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _emit(self, call, recs, timeline):
        for r in recs:
            timeline.append(r)
            self.hub.send({"type": "second", **r})

    def _run(self):
        call, timeline, heard = Call(self.det, self.tagger), [], []
        self.hub.send({"type": "start", "m": self.det.m, "device": self.det.dev, "engine": self.det.name})
        try:
            if self.mic:
                import sounddevice as sd
                q = queue.Queue()
                with sd.InputStream(samplerate=SR, channels=1, dtype="float32",
                                    blocksize=int(SR * CHUNK_S), callback=lambda d, *_: q.put(d[:, 0].copy())):
                    while not self.stop.is_set():
                        try:
                            chunk = q.get(timeout=0.5)
                            heard.append(chunk)
                            self._emit(call, call.feed(chunk, self.requested), timeline)
                        except queue.Empty:
                            pass
            else:
                n, t0 = int(SR * CHUNK_S), time.perf_counter()
                for i in range(0, len(self.wav), n):
                    if self.stop.is_set():
                        break
                    wait = t0 + (i + n) / SR - time.perf_counter()   # keep pace with the audio playing
                    if wait > 0:
                        time.sleep(wait)
                    self._emit(call, call.feed(self.wav[i:i + n], self.requested), timeline)
        except Exception as e:  # noqa: BLE001 - show it on the page, never crash the server
            self.hub.send({"type": "error", "message": f"{type(e).__name__}: {e}"})
        last = call.finish()
        if last:
            self.hub.send({"type": "turn", "turn": last})
        RUNS.mkdir(parents=True, exist_ok=True)
        out = RUNS / time.strftime("run_%Y%m%d_%H%M%S.json")
        out.write_text(json.dumps({"engine": self.det.name, "m": self.det.m, "seconds": timeline, "turns": call.turns}, indent=1))
        if heard:  # mic runs: keep the audio next to the timeline, for checking what the model heard
            import soundfile as sf
            sf.write(out.with_suffix(".wav"), np.concatenate(heard), SR)
        self.hub.send({"type": "end", "saved": str(out.relative_to(ROOT))})


def make_handler(runner, hub, audio_bytes, page):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self._send(200, page, "text/html; charset=utf-8")
            elif self.path == "/audio" and audio_bytes:
                self._send(200, audio_bytes, "audio/wav")
            elif self.path == "/events":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                q = hub.add()
                try:
                    while True:
                        try:
                            msg = q.get(timeout=10)
                            self.wfile.write(f"data: {json.dumps(msg)}\n\n".encode())
                        except queue.Empty:
                            self.wfile.write(b": keep-alive\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
                finally:
                    hub.drop(q)
            else:
                self._send(404, b"not found", "text/plain")

        def do_POST(self):
            if self.path == "/start":
                runner.start()
                self._send(200, b"ok", "text/plain")
            elif self.path == "/stop":
                runner.end()
                self._send(200, b"ok", "text/plain")
            else:
                self._send(404, b"not found", "text/plain")
    return H


def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--file", help="audio file (any rate; resampled to 16 kHz mono)")
    src.add_argument("--mic", action="store_true")
    ap.add_argument("--cpu", action="store_true", help="run on the laptop CPU (the brief's latency target)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--model", default="calls_e2v_s42", help="for --engine e2v-gru: folder in models/")
    ap.add_argument("--engine", choices=["v1", "e2v-base", "e2v-large", "e2v-gru", "e2v-clip"], default="v1",
                    help="v1 = WavLM + our call GRU; e2v-* = emotion2vec+ (trial, 8 Dec night)")
    ap.add_argument("--pushy-bot", action="store_true",
                    help="simulate a bot script that asks to 'push for payment today' every second, "
                         "to show the ladder and the latch blocking it")
    ap.add_argument("--tags", action="store_true",
                    help="run the sound tagger next to the model (crying, sigh, cough...; 9 Dec)")
    ap.add_argument("--m", type=float, default=None,
                    help="distressed scaling factor; default 0.28 for v1, 1.0 for emotion2vec+")
    a = ap.parse_args()
    wav, audio_bytes = None, b""
    if a.file:
        refuse_restricted(a.file)
        import io

        import soundfile as sf
        from phone_sim import _load
        wav = _load(a.file).astype(np.float32)
        buf = io.BytesIO()
        sf.write(buf, wav, SR, format="WAV")
        audio_bytes = buf.getvalue()
    if a.mic:
        try:
            import sounddevice  # noqa: F401
        except ImportError:
            sys.exit("Microphone needs the sounddevice package: pip install sounddevice")
    print("loading the model ...", flush=True)
    dev = "cpu" if a.cpu else None
    if a.engine == "v1":
        det = Detector(device=dev)
    elif a.engine == "e2v-gru":
        det = E2VGruDetector(ROOT / "models" / a.model, device=dev)
    elif a.engine == "e2v-clip":  # no memory: clip model on each 3 s window (9 Dec)
        det = E2VGruDetector(ROOT / "models" / "gru_e2v_s42", device=dev, memory=False)
    else:
        det = E2VDetector(a.engine.split("-")[1], device=dev)
    if a.m is not None:
        det.m = a.m
    hub = Hub()
    runner = Runner(det, hub, wav=wav, mic=a.mic, requested="push for payment today" if a.pushy_bot else None)
    if a.tags:
        from lucent.tagger import SoundTagger
        runner.tagger = SoundTagger(device=dev)
    page = (ROOT / "lucent" / "demo_page.html").read_bytes().replace(b"__MODE__", b"file" if a.file else b"mic")
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(runner, hub, audio_bytes, page))
    print(f"open http://localhost:{a.port} and press Start (engine: {det.name}, device: {det.dev}). Ctrl+C to stop.", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
