"""Calls whose audio arrives over the API."""
import threading
import time
import uuid

import numpy as np

from lucent import llm, profiles
from lucent.model import SR
from lucent.pipeline import Call, make_cry_addon
from lucent.flow import Closing

MAX_CHUNK_BYTES = SR * 4 * 30     # at most 30 s of float32 audio in one request
MAX_CALLS = 8                     # old ones are dropped; this is a demo server
KEPT_ENDED = 4                    # ended calls a screen can still read
PUSH = "push for payment today"
KEPT_S = 60                       # audio kept in memory per call, for speech recognition only


class Session:
    def __init__(self, call, pushy, saved, borrower=None, vulnerable=False):
        self.call, self.saved = call, saved
        self.borrower = borrower                # a profile, or None for the plain demo call
        self.name = borrower.name if borrower else llm.BORROWER
        self.amount = borrower.overdue if borrower else llm.OVERDUE
        self.vulnerable = vulnerable
        self.started = time.monotonic()
        self.requested = PUSH if pushy else None
        self.audio, self.start_s = np.zeros(0, np.float32), 0.0      # the last KEPT_S seconds
        self.answered = 0                       # turns the agent has replied to
        self.greeting = ""
        self.lines = []                         # what was said, for the reply model only
        self.tone = "calm"                      # of the last reply
        self.heard = None, None                 # state and red flag of the last speaking second
        self.check_ins = 0                      # in a row without an answer
        self.closing = Closing(self.amount, profiles.UNLIKELY_LATEST_DAYS    # the ticket being agreed
                               if borrower and "unlikely" in profiles.traits(borrower) else llm.LATEST_DAYS)
        self.ticketed, self.ticket = None, None         # what the call ended in, once it has: type, and as saved
        self.phone = False                      # a real phone call: the Chats page follows it
        self.records, self.log, self.ended = [], [], False      # what a screen following the call is shown

    def clock(self):
        """Seconds since the call started."""
        return round(time.monotonic() - self.started, 1)

    def feed(self, body):
        x = np.clip(samples(body), -1, 1)
        self.audio = np.concatenate([self.audio, x])
        extra = len(self.audio) - KEPT_S * SR
        if extra > 0:
            self.audio, self.start_s = self.audio[extra:], self.start_s + extra / SR
        records = self.call.feed(x, self.requested)
        self.records.extend(records)
        for r in records:
            if "reading" in r:
                self.heard = r["reading"]["state"], r["reading"].get("red_flag")
        return records

    def unanswered(self):
        """The audio of the borrower's turns since the agent last replied, or None."""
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
        self.open, self.ended = {}, {}
        self.lock = threading.Lock()        # one model, so one request uses it at a time

    def start(self, vulnerable=False, pushy=False, saved=False, borrower=None, phone=False):
        vulnerable = vulnerable or bool(borrower and borrower.vulnerable)
        with self.lock:
            sid = uuid.uuid4().hex[:12]
            call = Call(self.det, self.tagger, trace=True, vulnerable=vulnerable, cry=self.cry,
                        profile=borrower)
            self.open[sid] = Session(call, pushy, saved, borrower, vulnerable)
            self.open[sid].phone = phone
            while len(self.open) > MAX_CALLS:
                del self.open[next(iter(self.open))]
        return sid

    def get(self, sid):
        """The session, or KeyError."""
        return self.open[sid]

    def watch(self, sid):
        """The session, open or ended a moment ago, for a screen following it. KeyError if it is neither."""
        return self.open[sid] if sid in self.open else self.ended[sid]

    def latest_phone(self):
        """The newest phone call, open or ended, or None."""
        calls = [(sid, s) for sid, s in {**self.ended, **self.open}.items() if s.phone]
        return calls[-1] if calls else None

    def stop(self, sid):
        s = self.open.pop(sid)
        s.ended = True
        self.ended[sid] = s
        while len(self.ended) > KEPT_ENDED:
            del self.ended[next(iter(self.ended))]
        return s.call.finish()
