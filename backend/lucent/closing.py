"""How a call ends: an agreed date, the lender's latest date, or a person. A LangGraph graph.

Each box of the graph lists the only boxes it may go to, so no other step can happen. Every choice is a
rule written here; no language model picks an edge. The safety latch stays outside, in lucent/latch.py.
The call's context (what was offered, what was said) lives in the server's memory, one Session per call.

Runs after lucent/dialog.py and can only make Ava gentler or end the call: a handoff is never undone,
nothing is offered unless the voice reads calm.
The date limit comes from the borrower's profile, never from a language model. Every line
here is fixed text, so no model words a deadline.
"""
from datetime import date, timedelta
from typing import TypedDict

from lucent.jsonstub import stub_meteorjson

stub_meteorjson()
from langgraph.graph import END, START, StateGraph  # noqa: E402


TEXT = {
    "readback_en": "So you will pay {amount} by {date}. Shall I note that?",
    "readback_hi": "तो आप {date} तक {amount} का भुगतान करेंगे। क्या मैं यह लिख लूँ?",
    "final_en": "One last question. Will you pay {amount} by {date}?",
    "final_hi": "एक आख़िरी सवाल। क्या आप {date} तक {amount} का भुगतान करेंगे?",
    "bye_en": "All right, I have not noted a date. Thank you for your time. Goodbye.",
    "bye_hi": "ठीक है, मैंने कोई तारीख नहीं लिखी है। आपके समय के लिए धन्यवाद। नमस्ते।",
    "callback_en": "All right, we will call you tomorrow. Goodbye.",
    "callback_hi": "ठीक है, हम आपको कल कॉल करेंगे। नमस्ते।",
    "confirm_en": "Thank you. I have noted that you will pay on {date}. We will end the call here.",
    "confirm_hi": "धन्यवाद। मैंने लिख लिया है कि भुगतान {date} को होगा। अब मैं कॉल समाप्त करती हूँ।",
    "lastdate_en": "The latest date I can offer is {date}. Would that work?",
    "lastdate_hi": "मैं ज़्यादा से ज़्यादा {date} तक का समय दे सकती हूँ। क्या यह ठीक रहेगा?",
    "refused_en": "I understand. I'm connecting you to a colleague who can look at this with you. Please stay on the line.",
    "refused_hi": "मैं समझ सकती हूँ। मैं आपको हमारे एक साथी से जोड़ रही हूँ, जो आपके साथ इस पर बात करेंगे। कृपया लाइन पर बने रहिए।",
}
ASKING = ("lastdate", "readback", "final")      # these lines end in a question
ENDING = {"confirm": "agreed to pay", "bye": "not agreed", "callback": "asked for a call back"}
LATEST_DAYS = 10            # the latest pay date, counted from the day of the call
MONTHS = {"en": "January February March April May June July August September October November December",
          "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर"}


def spoken_amount(amount, lang):
    if amount == 5000:
        return "five thousand" if lang == "en" else "पाँच हज़ार"
    return f"{amount:,} {'rupees' if lang == 'en' else 'रुपये'}"


def spoken_date(day, lang):
    return f"{day.day} {MONTHS[lang].split()[day.month - 1]}"


def asked_by(today, lang):
    """The date the opening line asks them to pay by, spoken: a date, never a weekday's name."""
    return spoken_date(proposed("open", today, None), lang)


def proposed(move, today, latest):
    """The date Ava's line asks them to agree to, or None."""
    if move in ("open", "ask_date"):
        return today + timedelta(days=(4 - today.weekday()) % 7 or 7)     # "by Friday?"
    return {"push": today, "lastdate": latest}.get(move)


TENSE = ("slow down and empathise", "offer restructuring")     # the action ladder is above "continue"
# Their own "yes" or date is read back and noted in every voice but distressed: a borrower who agrees unasked is not
# ignored. Nothing else follows from it unless the voice is calm: no day is asked for, no later date offered, and an
# answer to the last question does not count.
CAN_AGREE = ("calm", "angry", "stressed", "resigned")


class Turn(TypedDict, total=False):
    """What the graph knows when the borrower has finished a turn."""
    handoff: bool          # dialog.py or the latch already chose a person
    state: str | None      # the voice model's state
    action: str | None     # the action ladder's step
    label: str | None      # agent.judge on their words
    day: date | None       # the date they offered
    asked: date | None     # the date Ava's last payment question proposed
    offered: bool          # the latest date has been said
    last: str | None       # Ava's last question: "readback", "final" or another line
    today: date
    latest: date | None
    move: str | None       # out: Ava's line, or None to keep dialog.py's
    date_said: date | None
    why: str


def _say(move, why="", day=lambda t: None):
    return lambda t: {"move": move, "date_said": day(t), "why": why}


def _agreed_day(t):
    return t.get("asked") if t["label"] == "yes" else t.get("day")


def from_listen(t):
    if t.get("handoff"):
        return "hand_off"
    if t["label"] == "call_back":       # their own request, so it does not wait for a calm voice
        return "call_back"
    if t.get("last") == "final" and t["label"] is not None:
        return "final_answer"
    if t["label"] in ("yes", "date") and t["state"] in CAN_AGREE:
        return "agreement"
    if t["state"] != "calm" or t["label"] is None:
        return "keep_line"
    if t["label"] == "later":
        return "more_time"
    return "refused" if t["label"] == "no" and t["offered"] else "keep_line"


def from_agreement(t):
    day, latest = _agreed_day(t), t.get("latest")
    if day is None or day < t["today"]:      # asking for a day is pressure too
        return "keep_line" if t["state"] != "calm" or t.get("action") in TENSE else "ask_date"
    if latest is not None and day > latest:
        return "more_time" if t["state"] == "calm" else "keep_line"
    # A date is noted only after it has been read back and they said yes to it.
    if t.get("last") == "readback" and (t["label"] == "yes" or day == t.get("asked")):
        return "confirm"
    return "read_back"


def final_day(t):
    """The date they agreed to in answer to the last question, or None."""
    if t["state"] != "calm":
        return None
    day = _agreed_day(t)
    if day is None or day < t["today"] or (t.get("latest") is not None and day > t["latest"]):
        return None
    return day


def from_final(t):
    return "confirm" if final_day(t) else "bye"


def from_more_time(t):
    latest = t.get("latest")
    if latest is None or latest < t["today"]:
        return "keep_line"
    if t["offered"]:
        return "refused"
    return "keep_line" if t.get("action") in TENSE else "last_date"     # a deadline is pressure


def _build():
    g = StateGraph(Turn)
    nodes = {
        "listen": lambda t: {},
        "agreement": lambda t: {},
        "more_time": lambda t: {},
        "final_answer": lambda t: {},
        "read_back": _say("readback", "read back before it is noted", _agreed_day),
        "bye": _say("bye", "the last question was not agreed to"),
        "call_back": _say("callback", "they asked to be called later"),
        "hand_off": _say(None),
        "keep_line": _say(None),
        "refused": _say("refused", "refused the latest date"),
        "ask_date": _say("ask_date", "they agreed, but no date yet"),
        "confirm": _say("confirm", "they agreed to a date",
                        lambda t: final_day(t) if t.get("last") == "final" else _agreed_day(t)),
        "last_date": _say("lastdate", "they want more time: the latest date on record", lambda t: t["latest"]),
    }
    for name, node in nodes.items():
        g.add_node(name, node)
    g.add_edge(START, "listen")
    g.add_conditional_edges("listen", from_listen,
                            ["hand_off", "call_back", "final_answer", "keep_line", "agreement",
                             "more_time", "refused"])
    g.add_conditional_edges("final_answer", from_final, ["confirm", "bye"])
    g.add_conditional_edges("agreement", from_agreement, ["ask_date", "keep_line", "read_back", "more_time", "confirm"])
    g.add_conditional_edges("more_time", from_more_time, ["keep_line", "refused", "last_date"])
    for end in ("hand_off", "keep_line", "refused", "ask_date", "read_back", "confirm", "last_date",
                "bye", "call_back"):
        g.add_edge(end, END)
    return g.compile()


GRAPH = _build()


def decide(label, day=None, *, state, asked, offered, today, latest,
           action="continue", handoff=False, path=None, last=None):
    """One borrower turn through GRAPH. Returns (move, date, why), or None to keep dialog.py's line.
    path: a list to fill with the boxes this turn went through, in order, for the screen."""
    turn = dict(label=label, day=day, state=state, action=action, asked=asked, offered=offered,
                today=today, latest=latest, handoff=handoff, last=last)
    out = turn
    for mode, chunk in GRAPH.stream(turn, stream_mode=["updates", "values"]):
        if mode == "values":
            out = chunk
        elif path is not None:
            path.extend(chunk)
    return (out["move"], out["date_said"], out["why"]) if out.get("move") else None


def stalled(*, state, action, latest, today):
    """The call is going nowhere. One last question if a deadline is fair to put to them, else goodbye. Never a
    handoff: not answering is not a reason to take a person's time. Returns (move, date, why)."""
    if state != "calm" or action in TENSE or latest is None or latest < today:
        return "bye", None, "going nowhere, and a last question would be pressure"
    return "final", latest, "going nowhere: one last question"
