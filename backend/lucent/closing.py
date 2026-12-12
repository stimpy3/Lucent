"""How a call ends: an agreed date, the lender's latest date, or a person. A LangGraph graph.

Each box of the graph lists the only boxes it may go to, so no other step can happen. Every choice is a
rule written here; no language model picks an edge. The safety latch stays outside, in lucent/latch.py.
The call's context (what was offered, what was said) lives in the server's memory, one Session per call.

Runs after lucent/dialog.py and can only make Ava gentler or end the call: a handoff is never undone,
nothing is offered unless the voice reads calm, and a vulnerable borrower hears no date and no amount.
The date limit comes from the customer record (customers.json), never from a language model. Every line
here is fixed text, so no model words a deadline.
"""
import json
from datetime import date, timedelta
from pathlib import Path
from typing import TypedDict

from lucent.jsonstub import stub_meteorjson

stub_meteorjson()
from langgraph.graph import END, START, StateGraph  # noqa: E402

CUSTOMERS = Path(__file__).resolve().parent.parent / "customers.json"

TEXT = {
    "confirm_en": "Thank you. I have noted that you will pay on {date}. We will end the call here.",
    "confirm_hi": "धन्यवाद। मैंने लिख लिया है कि भुगतान {date} को होगा। अब मैं कॉल समाप्त करती हूँ।",
    "lastdate_en": "The latest date I can offer is {date}. Would that work?",
    "lastdate_hi": "मैं ज़्यादा से ज़्यादा {date} तक का समय दे सकती हूँ। क्या यह ठीक रहेगा?",
    "gentle_en": "That's alright, there's no hurry. Take your time. Shall I connect you to one of my colleagues?",
    "gentle_hi": "कोई बात नहीं, कोई जल्दी नहीं है। आराम से बताइए। क्या मैं आपको हमारे किसी साथी से जोड़ दूँ?",
    "refused_en": "I understand. I'm connecting you to a colleague who can look at this with you. Please stay on the line.",
    "refused_hi": "मैं समझ सकती हूँ। मैं आपको हमारे एक साथी से जोड़ रही हूँ, जो आपके साथ इस पर बात करेंगे। कृपया लाइन पर बने रहिए।",
}
ASKING = ("lastdate", "gentle")      # these lines end in a question
MONTHS = {"en": "January February March April May June July August September October November December",
          "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर"}


def customer(key="demo", path=CUSTOMERS):
    """The record, with latest_date as a date (None if missing: then no date is ever offered)."""
    record = dict(json.loads(Path(path).read_text(encoding="utf-8"))["customers"][key])
    record["latest_date"] = date.fromisoformat(record["latest_date"]) if record.get("latest_date") else None
    return record


def spoken_date(day, lang):
    return f"{day.day} {MONTHS[lang].split()[day.month - 1]}"


def proposed(move, today, latest):
    """The date Ava's line asks them to agree to, or None."""
    if move in ("open", "ask_date"):
        return today + timedelta(days=(4 - today.weekday()) % 7 or 7)     # "by Friday?"
    return {"push": today, "lastdate": latest}.get(move)


TENSE = ("slow down and empathise", "offer restructuring")     # the action ladder is above "continue"


class Turn(TypedDict, total=False):
    """What the graph knows when the borrower has finished a turn."""
    handoff: bool          # dialog.py or the latch already chose a person
    vulnerable: bool
    state: str | None      # the voice model's state
    action: str | None     # the action ladder's step
    label: str | None      # agent.judge on their words
    day: date | None       # the date they offered
    asked: date | None     # the date Ava's last payment question proposed
    offered: bool          # the latest date has been said
    gentle_said: bool
    agreed_words: bool     # the keyword matcher heard yes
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
    if t["vulnerable"]:
        return "vulnerable"
    if t["state"] != "calm" or t["label"] is None:
        return "keep_line"
    if t["label"] in ("yes", "date"):
        return "agreement"
    if t["label"] == "later":
        return "more_time"
    return "refused" if t["label"] == "no" and t["offered"] else "keep_line"


def from_vulnerable(t):
    return "refused" if t["gentle_said"] and (t["label"] == "yes" or t["agreed_words"]) else "gentle"


def from_agreement(t):
    day, latest = _agreed_day(t), t.get("latest")
    if day is None:
        return "ask_date" if t["label"] == "yes" else "keep_line"
    if latest is not None and day > latest:
        return "more_time"
    return "confirm" if day >= t["today"] else "keep_line"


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
        "vulnerable": lambda t: {},
        "agreement": lambda t: {},
        "more_time": lambda t: {},
        "hand_off": _say(None),
        "keep_line": _say(None),
        "gentle": _say("gentle", "vulnerable borrower: no date, no amount"),
        "refused": lambda t: {"move": "refused", "date_said": None, "why":
                              "vulnerable borrower asked for a colleague" if t["vulnerable"]
                              else "refused the latest date"},
        "ask_date": _say("ask_date", "they agreed, but no date yet"),
        "confirm": _say("confirm", "they agreed to a date", _agreed_day),
        "last_date": _say("lastdate", "they want more time: the latest date on record", lambda t: t["latest"]),
    }
    for name, node in nodes.items():
        g.add_node(name, node)
    g.add_edge(START, "listen")
    g.add_conditional_edges("listen", from_listen,
                            ["hand_off", "vulnerable", "keep_line", "agreement", "more_time", "refused"])
    g.add_conditional_edges("vulnerable", from_vulnerable, ["refused", "gentle"])
    g.add_conditional_edges("agreement", from_agreement, ["ask_date", "keep_line", "more_time", "confirm"])
    g.add_conditional_edges("more_time", from_more_time, ["keep_line", "refused", "last_date"])
    for end in ("hand_off", "keep_line", "gentle", "refused", "ask_date", "confirm", "last_date"):
        g.add_edge(end, END)
    return g.compile()


GRAPH = _build()


def decide(label, day=None, *, state, vulnerable, asked, offered, gentle_said, agreed_words, today, latest,
           action="continue", handoff=False):
    """One borrower turn through GRAPH. Returns (move, date, why), or None to keep dialog.py's line."""
    out = GRAPH.invoke(dict(label=label, day=day, state=state, action=action, vulnerable=vulnerable,
                            asked=asked, offered=offered, gentle_said=gentle_said, agreed_words=agreed_words,
                            today=today, latest=latest, handoff=handoff))
    return (out["move"], out["date_said"], out["why"]) if out.get("move") else None
