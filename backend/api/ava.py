"""Ava in Hindi or English, on Sarvam (14 Dec). Used when SARVAM_API_KEY is set; without it the offline Ava
(lucent/llm.py, lucent/flow.py) runs as before.

Sarvam hears, words and speaks; Groq (or Sarvam) reads what a reply means. So the borrower's audio and words
leave this machine. The voice states, the tone and the latch stay local: words only choose Ava's line and the
ticket. The line is picked by rules (lucent/dialog.py, lucent/closing.py), never by the reply model.
"""
import base64
import logging
from datetime import date, datetime, time, timedelta

from lucent import agent, closing, llm, profiles
from lucent.dialog import LINES, Dialog
from lucent.tickets import Offer, close_by

log = logging.getLogger("lucent")
LANGUAGES = ("hi", "en")
STUCK_LIMIT = 3             # replies in a row that reach no new step before the last question
STEPS = {"thank": 2, "readback": 3, "restructure": 4, "final": 4, "push": 4, "lastdate": 5}
# lines this demo needs on top of closing.TEXT: silence, and an opening with no amount or date
TEXT = {
    "checkin_en": "Are you still there? Please take your time.",
    "checkin_hi": "क्या आप सुन पा रहे हैं? आराम से बताइए।",
    "checkin_again_en": "I am still on the line. Can you hear me?",
    "checkin_again_hi": "मैं लाइन पर हूँ। क्या आप मेरी आवाज़ सुन सकते हैं?",
    "noanswer_en": "I cannot hear you, so we will call you another time. Goodbye.",
    "noanswer_hi": "आपकी आवाज़ नहीं आ रही है, हम बाद में कॉल करेंगे। नमस्ते।",
    "gentle_en": "Hello, Ava, an AI assistant from Lucent. This call is recorded, analysed and may be shared. "
                 "Say stop if you object. How are you doing?",
    "gentle_hi": "नमस्ते, मैं एवा, ल्यूसेंट की एआई सहायक। यह कॉल रिकॉर्ड और जाँची जाती है, और शेयर हो सकती है। "
                 "न चाहें तो स्टॉप बोलिए। आप कैसे हैं?",
}
GENTLE = ("empathise", "repeat", "callback", "bye")     # all a vulnerable borrower is ever told


class Talk:
    """What Ava remembers of one call."""

    def __init__(self, lang, borrower, vulnerable):
        self.lang, self.vulnerable = lang, vulnerable
        self.amount = borrower.overdue if borrower else llm.OVERDUE
        self.notes = borrower.notes if borrower else ""
        days = (profiles.UNLIKELY_LATEST_DAYS if borrower and "unlikely" in profiles.traits(borrower)
                else closing.LATEST_DAYS)
        self.latest = None if vulnerable else date.today() + timedelta(days=days)     # no deadline for them
        self.dialog = Dialog()
        self.history = []                       # ("ava" | "borrower", words)
        self.last, self.proposed, self.offered, self.final_asked = "open", None, False, False
        self.question, self.soft = None, None   # the question awaiting a reply, and the labels that answer it
        self.explained, self.pending, self.queried = [], None, set()
        self.dodges, self.avoided = [], None    # why each reply was a dodge; the question they dodged
        self.pressure = False                   # the screen's "try to pressure" switch
        # for the screen and its report
        self.flow, self.refused, self.why = None, False, None
        self.states, self.outcome, self.lock, self.agreed_date = [], None, None, None
        self.step, self.stuck = 1, 0

    def said(self, move, words, day=None, how="fixed line"):
        """Ava said a line: remember what was asked."""
        fixed_covers = move in ("open", "ask_date") and self.pending in ("question_amount", "question_loan")
        if self.pending and move != "handoff" and (how == "model" or fixed_covers):
            self.explained.append(self.pending)
        self.pending = None
        self.history.append(("ava", words))
        if move in ("repeat", "thank", "checkin", "checkin_again"):
            return
        self.question = words if move in agent.PAYMENT_MOVES or move in agent.SOFT_MOVES else None
        self.soft = agent.SOFT_MOVES.get(move)
        self.last = move
        self.proposed = day if move in ("readback", "final") else closing.proposed(move, date.today(), self.latest)
        self.offered = self.offered or move == "lastdate"

    def judged(self, label):
        """An answer clears the dodges. A dodge is off-topic talk, asking to repeat, or asking a checklist
        question again. True for a first checklist question: fair to ask, so it is not "going nowhere"."""
        fair = label in agent.TOPICS and label not in self.queried
        if fair:
            self.queried.add(label)
        if label in agent.ANSWERS:
            self.dodges = []
            return fair
        if label == "off_topic":
            why = "talked about something else"
        elif label == "repeat":
            why = "asked Ava to say it again"
        elif label in self.explained:
            why = f"asked {agent.TOPICS[label]} again, after Ava had answered"
        else:
            if label in agent.TOPICS:
                self.pending = label
            return fair
        self.dodges.append(why)
        self.avoided = self.question
        return fair

    def evading(self):
        if len(self.dodges) >= agent.UNANSWERED_FLAG:
            return {"question": self.avoided, "why": self.dodges}

    def answered(self):
        return [agent.TOPICS[topic] for topic in self.explained]

    def going_nowhere(self, move, fair):
        step = STEPS.get(move, 0)
        if step > self.step:
            self.step, self.stuck = step, 0
        elif not fair:
            self.stuck += 1
        return self.stuck >= STUCK_LIMIT


class Ava:
    """One per server. voice: hears, words and speaks (lucent/sarvam.py). judge: reads the replies."""

    def __init__(self, voice, judge=None):
        self.voice, self.judge = voice, judge or voice

    def audio(self, words, lang, keep=True):
        """The words as base64 WAV, or None: the screen then uses the browser's voice."""
        try:
            return base64.b64encode(self.voice.speech(words, lang, keep=keep)).decode()
        except Exception as e:  # noqa: BLE001 - no internet or no credits must not end the call
            log.warning("no speech from %s: %s", self.voice.name, type(e).__name__)

    def hear(self, clip, lang):
        try:
            return self.voice.text(clip, lang)
        except Exception as e:  # noqa: BLE001 - Ava asks them to repeat
            log.warning("speech recognition failed: %s", type(e).__name__)
            return ""

    def fixed(self, talk, name, day=None):
        """The words of a line that no model writes."""
        key, amount = f"{name}_{talk.lang}", closing.spoken_amount(talk.amount, talk.lang)
        if key in TEXT:
            return TEXT[key]
        if key in closing.TEXT:
            return closing.TEXT[key].format(date=day and closing.spoken_date(day, talk.lang), amount=amount)
        return LINES[key]["text"].replace("{amount}", amount)

    def words(self, talk, name, state, action, tone, day=None):
        """(what to say, "model" or why it is a fixed line)."""
        if name in agent.TASKS:
            return agent.word(self.voice, f"{name}_{talk.lang}", talk.lang, state, action, talk.history,
                              talk.amount, talk.notes, tone)
        return self.fixed(talk, name, day), "fixed line"

    def choose(self, talk, text, state, action, allowed=()):
        """One finished turn -> (move, date, why, their words said yes). "handoff" = a person takes over."""
        asked_in = talk.question or next((words for who, words in reversed(talk.history) if who == "ava"), None)
        said = agent.judge(self.judge, asked_in, text)
        label = said if talk.question else None
        if talk.soft and label not in talk.soft:
            label = None
        if said == "call_back":             # their own request: it counts whatever Ava asked
            label = said
        day = agent.pay_date(self.voice, text, date.today()) if label == "date" else None
        agreed = label == "yes" or day is not None
        fair = talk.judged(label)
        answer = talk.dialog.reply(text, talk.lang, state, action, allowed, False, talk.pressure, label=said)
        talk.refused, talk.why = answer["refused"], answer["why"]
        path = []
        talk.states.append(state)
        flow = talk.flow = {"heard": text, "read_as": said, "path": path, "line": "handoff", "why": answer["why"],
                            "handoff": True, "unanswered": len(talk.dodges), "stuck": talk.stuck}
        if answer["handoff"]:
            talk.lock = answer["why"]
            return "handoff", None, answer["why"], agreed
        if text:
            talk.history.append(("borrower", text))
        move = closing.decide(label, day, state=state, asked=talk.proposed, offered=talk.offered, action=action,
                              today=date.today(), latest=talk.latest, last=talk.last, path=path)
        stuck, line = False, answer["line"].rsplit("_", 1)[0]
        if not move:
            if talk.final_asked and talk.last == "final":
                move = "bye", None, "the last question was not agreed to"
            else:
                stuck = talk.going_nowhere(line, fair)
        elif move[0] not in closing.ENDING and move[0] != "refused":
            stuck = talk.going_nowhere(move[0], fair)
        if stuck:
            move = (("bye", None, "the last question was not agreed to") if talk.final_asked else
                    closing.stalled(state=state, action=action, latest=talk.latest, today=date.today()))
        name, day, why = move or (line, None, answer["why"])
        talk.final_asked = talk.final_asked or name == "final"
        flow["why"], talk.why = why, why
        flow["stuck"] = talk.stuck
        if name == "refused":
            talk.lock = why
            return "handoff", None, why, agreed
        if talk.vulnerable and name not in GENTLE:
            name, day = "empathise", None
        flow.update(line=name, handoff=False)
        if name in closing.ENDING or name == "noanswer":
            talk.outcome = closing.ENDING.get(name, "not agreed")
            talk.agreed_date = day if name == "confirm" else None
        return name, day, why, agreed


def ticket_for(move, day, text):
    """The ticket an ending leaves, in the desk's own types, or None."""
    if move == "confirm":
        return Offer("promise", text, datetime.combine(day, time(23, 59)), "")
    kind = {"bye": "no_outcome", "noanswer": "no_outcome", "callback": "call_back"}.get(move)
    return kind and Offer(kind, text, close_by(kind, text, datetime.now()), "")
