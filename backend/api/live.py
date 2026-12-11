"""The desk's live line: one run at a time, from a microphone on this machine or an audio file,
streamed to every open page."""
import json
import queue
import threading
import time

import numpy as np

from lucent.pipeline import SR, Call, make_cry_addon

CHUNK_S = 0.25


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
    def __init__(self, det, hub, runs_dir, tagger=None, wav=None, mic=False, requested=None, save_audio=False,
                 model_lock=None):
        self.det, self.hub, self.runs_dir, self.tagger = det, hub, runs_dir, tagger
        self.cry = make_cry_addon(det, tagger)
        self.wav, self.mic = wav, mic
        self.requested = requested      # what the (simulated) bot script asks for every second
        self.save_audio = save_audio    # off unless asked: recordings are personal data
        self.model_lock = model_lock or threading.Lock()
        self.thread, self.stop = None, threading.Event()

    def end(self):
        if self.thread and self.thread.is_alive():
            self.stop.set()
            self.thread.join()

    def start(self):
        if self.wav is None and not self.mic:
            raise ValueError("no audio: upload a file or start the server with --mic")
        self.end()
        self.stop.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _feed(self, call, chunk, timeline):
        with self.model_lock:
            records = call.feed(chunk, self.requested)
        for r in records:
            timeline.append(r)
            self.hub.send({"type": "second", **r})

    def _microphone(self, call, timeline, heard):
        import sounddevice as sd
        q = queue.Queue()
        with sd.InputStream(samplerate=SR, channels=1, dtype="float32", blocksize=int(SR * CHUNK_S),
                            callback=lambda d, *_: q.put(d[:, 0].copy())):
            while not self.stop.is_set():
                try:
                    chunk = q.get(timeout=0.5)
                except queue.Empty:
                    continue
                if self.save_audio:
                    heard.append(chunk)
                self._feed(call, chunk, timeline)

    def _file(self, call, timeline, wav):
        n, t0 = int(SR * CHUNK_S), time.perf_counter()
        for i in range(0, len(wav), n):
            wait = t0 + (i + n) / SR - time.perf_counter()      # keep pace with the audio playing
            if self.stop.wait(max(wait, 0)):
                break
            self._feed(call, wav[i:i + n], timeline)

    def _run(self):
        call, timeline, heard = Call(self.det, self.tagger, cry=self.cry), [], []
        self.hub.send({"type": "start", "m": self.det.m, "device": self.det.dev, "engine": self.det.name})
        try:
            if self.wav is not None:
                self._file(call, timeline, self.wav)
            else:
                self._microphone(call, timeline, heard)
        except Exception as e:  # noqa: BLE001 - show it on the page, never crash the server
            self.hub.send({"type": "error", "message": f"{type(e).__name__}: {e}"})
        last = call.finish()
        if last:
            self.hub.send({"type": "turn", "turn": last})
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        out = self.runs_dir / time.strftime("run_%Y%m%d_%H%M%S.json")
        out.write_text(json.dumps({"engine": self.det.name, "m": self.det.m, "seconds": timeline, "turns": call.turns},
                                  indent=1))
        if heard:
            import soundfile as sf
            sf.write(out.with_suffix(".wav"), np.concatenate(heard), SR)
        self.hub.send({"type": "end", "saved": out.name})
