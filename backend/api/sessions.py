"""Calls whose audio arrives over the API (the dev page, the talk screen, later a phone line)."""
import itertools
import threading

import numpy as np

from lucent.pipeline import SR, Call

MAX_CHUNK_BYTES = SR * 4 * 30     # at most 30 s of float32 audio in one request
MAX_CALLS = 8                     # old ones are dropped; this is a demo server
PUSH = "push for payment today"


class Session:
    def __init__(self, call, pushy):
        self.call = call
        self.requested = PUSH if pushy else None

    def feed(self, body):
        return self.call.feed(np.clip(samples(body), -1, 1), self.requested)


def samples(body):
    """Raw 16 kHz mono float32 bytes -> array, or ValueError."""
    if not 0 < len(body) <= MAX_CHUNK_BYTES or len(body) % 4:
        raise ValueError("send 1 to 30 s of 16 kHz float32 audio")
    x = np.frombuffer(body, "<f4")
    if not np.isfinite(x).all():
        raise ValueError("audio holds values that are not numbers")
    return x


class Sessions:
    def __init__(self, det, tagger=None):
        self.det, self.tagger = det, tagger
        self.open = {}
        self.ids = itertools.count(1)
        self.lock = threading.Lock()        # one model, so one request uses it at a time

    def start(self, vulnerable=False, pushy=False):
        with self.lock:
            sid = f"C-{next(self.ids)}"
            self.open[sid] = Session(Call(self.det, self.tagger, trace=True, vulnerable=vulnerable), pushy)
            while len(self.open) > MAX_CALLS:
                del self.open[next(iter(self.open))]
        return sid

    def get(self, sid):
        """The session, or KeyError."""
        return self.open[sid]

    def stop(self, sid):
        call = self.open.pop(sid).call
        return call.finish()
