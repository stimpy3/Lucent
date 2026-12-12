"""Calls whose audio arrives over the API (the dev page, the talk screen, later a phone line)."""
import itertools
import threading

import numpy as np

from lucent.agent import ANSWERS, ASKS, PAYMENT_MOVES, SOFT_MOVES, TOPICS
from lucent import closing
from lucent.dialog import Dialog
from lucent.pipeline import SR, Call, make_cry_addon

# How far each of Ava's lines takes the call. Only a step not reached before counts as moving forward.
STEPS = {"open": 1, "ask_date": 1, "restructure": 2, "gentle": 2, "lastdate": 3, "confirm": 4}
STUCK_LIMIT = 4             # replies in a row that move nothing forward before a person takes over
MAX_CHUNK_BYTES = SR * 4 * 30     # at most 30 s of float32 audio in one request
MAX_CALLS = 8                     # old ones are dropped; this is a demo server
PUSH = "push for payment today"
KEPT_S = 60                       # audio kept in memory per call, for speech recognition only


class Session:
    def __init__(self, call, pushy, record, vulnerable=False):
        self.call = call
        self.record, self.vulnerable = record, vulnerable      # the customer's stored details
        self.proposed, self.offered, self.gentle_said = None, False, False
        self.agreed, self.ended, self.outcome = None, False, None
        self.states = []                        # the voice state at each of Ava's replies
        self.requested = PUSH if pushy else None
        self.dialog = Dialog()
        self.history = []      # ("ava" | "borrower", words): what the language model is told
        self.audio, self.start_s = np.zeros(0, np.float32), 0.0      # the last KEPT_S seconds
        self.answered = 0                       # turns Ava has replied to
        self.step, self.stuck = 1, 0            # the opening asks for a date; replies since the last new step
        self.question, self.asking = None, None    # question awaiting a reply: Ava's words, and in short
        self.soft = None                        # for a softer question: the labels that count
        self.dodges, self.avoided = [], None       # why each reply was a dodge; the question they dodged
        self.explained, self.pending = [], None    # checklist: questions Ava has answered; one she owes
        self.state, self.action, self.allowed = None, None, []      # state, action: last second with speech
        self.low, self.mismatch = None, None    # how they sounded low since Ava last replied; a yes said that way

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
                if self.state == "distressed":
                    self.low = "distressed"
                elif r.get("brief", {}).get("state") == "resigned":
                    self.low = self.low or "possibly resigned"
            if "allowed" in r:      # also on skipped seconds: poor audio takes pressure away at once
                self.allowed = r["allowed"]
        return records

    def asked_line(self, line_id, words, how):
        """Ava said a line. It answers the question they just asked if the model worded it (it is told
        to answer), or if it is the fixed date question, which names the amount and the instalment.
        "repeat" leaves the payment question open."""
        move = line_id.rsplit("_", 1)[0]
        fixed_covers = move in ("open", "ask_date") and self.pending in ("question_amount", "question_loan")
        if self.pending and move != "handoff" and (how == "model" or fixed_covers):
            self.explained.append(self.pending)
        self.pending = None
        if move != "repeat":
            self.question = words if move in PAYMENT_MOVES or move in SOFT_MOVES else None
            self.soft = SOFT_MOVES.get(move)
            self.asking = ASKS.get(move)

    def judged(self, label):
        """label: agent.judge on a reply to the payment question. An answer clears the count. A dodge is
        off-topic talk, asking to repeat, or asking something on the checklist again. A first question,
        another question, or None counts for nothing."""
        if label in ANSWERS:
            self.dodges = []
            return
        if label == "off_topic":
            why = "talked about something else"
        elif label == "repeat":
            why = "asked Ava to say it again"
        elif label in self.explained:
            why = f"asked {TOPICS[label]} again, after Ava had answered"
        else:
            if label in TOPICS:
                self.pending = label
            return
        self.dodges.append(why)
        self.avoided = self.asking

    def words_and_voice(self, agreed):
        """agreed: their words said yes, to this reply's turn. Returns a note for the screen if the voice did not
        sound like it. Shown only: it changes no line and no action."""
        low, self.low = self.low, None
        if not (agreed and low):
            return None
        self.mismatch = f"agreed in words, but the voice sounded {low}: a person should check"
        return self.mismatch

    def going_nowhere(self, line_id):
        """line_id: the line Ava is about to say in reply. True on the STUCK_LIMIT-th reply in a row that
        reaches no new step. It goes by Ava's own lines, so a wrong label cannot reset it."""
        step = STEPS.get(line_id.rsplit("_", 1)[0], 0)
        if step > self.step:
            self.step, self.stuck = step, 0
        else:
            self.stuck += 1
        return self.stuck >= STUCK_LIMIT

    def report(self):
        """What the call came to, for the screen. Not written to disk."""
        latest = self.record["latest_date"]
        return {"customer": self.record["name"], "amount": self.record["amount"],
                "latest_date": latest.isoformat() if latest else None,
                "agreed_date": self.agreed.isoformat() if self.agreed else None,
                "outcome": self.outcome or "not completed: no date agreed",
                "voice_states": self.states, "check": self.mismatch, "evading": self.dodges, "answered": self.checklist(),
                "conversation": [{"who": who, "text": text} for who, text in self.history]}

    def checklist(self):
        return [TOPICS[t] for t in self.explained]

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
    def __init__(self, det, tagger=None, customers=closing.CUSTOMERS):
        self.customers = customers
        self.det, self.tagger = det, tagger
        self.cry = make_cry_addon(det, tagger)
        self.open = {}
        self.ids = itertools.count(1)
        self.lock = threading.Lock()        # one model, so one request uses it at a time

    def start(self, vulnerable=False, pushy=False):
        with self.lock:
            sid = f"C-{next(self.ids)}"
            self.open[sid] = Session(Call(self.det, self.tagger, trace=True, vulnerable=vulnerable, cry=self.cry), pushy,
                                     closing.customer(path=self.customers), vulnerable)
            while len(self.open) > MAX_CALLS:
                del self.open[next(iter(self.open))]
        return sid

    def get(self, sid):
        """The session, or KeyError."""
        return self.open[sid]

    def stop(self, sid):
        call = self.open.pop(sid).call
        return call.finish()
