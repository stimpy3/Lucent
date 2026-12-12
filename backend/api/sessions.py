"""Calls whose audio arrives over the API (the dev page, the talk screen, later a phone line)."""
import itertools
import threading

import numpy as np

from lucent.dialog import Dialog
from lucent.pipeline import SR, Call, make_cry_addon

MAX_CHUNK_BYTES = SR * 4 * 30     # at most 30 s of float32 audio in one request
MAX_CALLS = 8                     # old ones are dropped; this is a demo server
PUSH = "push for payment today"
KEPT_S = 60                       # audio kept in memory per call, for speech recognition only


class Session:
    def __init__(self, call, pushy):
        self.call = call
        self.requested = PUSH if pushy else None
        self.dialog = Dialog()
        self.history = []      # ("ava" | "borrower", words): what the language model is told
        self.audio, self.start_s = np.zeros(0, np.float32), 0.0      # the last KEPT_S seconds
        self.answered = 0                       # turns Ava has replied to
        self.state, self.action, self.allowed = None, None, []      # state, action: last second with speech

    def feed(self, body):
        x = np.clip(samples(body), -1, 1)
        self.audio = np.concatenate([self.audio, x])
        extra = len(self.audio) - KEPT_S * SR
        if extra > 0:
            self.audio, self.start_s = self.audio[extra:], self.start_s + extra / SR
        records = self.call.feed(x, self.requested)
        for r in records:
            if r["speech"]:
                self.state, self.action = r["reading"]["state"], r["action"]
            if "allowed" in r:      # also on skipped seconds: poor audio takes pressure away at once
                self.allowed = r["allowed"]
        return records

    def unanswered(self):
        """The audio of the borrower's turns since Ava last replied, or None."""
        turns = self.call.turns[self.answered:]
        if not turns:
            return None
        self.answered = len(self.call.turns)
        a, b = (int(max(0.0, t - self.start_s) * SR) for t in (turns[0]["start"], turns[-1]["end"]))
        return self.audio[a:b].copy()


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
        self.cry = make_cry_addon(det, tagger)
        self.open = {}
        self.ids = itertools.count(1)
        self.lock = threading.Lock()        # one model, so one request uses it at a time

    def start(self, vulnerable=False, pushy=False):
        with self.lock:
            sid = f"C-{next(self.ids)}"
            self.open[sid] = Session(Call(self.det, self.tagger, trace=True, vulnerable=vulnerable, cry=self.cry), pushy)
            while len(self.open) > MAX_CALLS:
                del self.open[next(iter(self.open))]
        return sid

    def get(self, sid):
        """The session, or KeyError."""
        return self.open[sid]

    def stop(self, sid):
        call = self.open.pop(sid).call
        return call.finish()
