"""Ava's turn about a ticket, as a LangGraph graph: what the borrower said in, her next line out.

Each box lists the only boxes it may go to, so no other step can happen. Every edge is a rule written
here; the reply model only names the ticket type (tickets.sort). There is no box for a hand-off: the
safety latch stays outside, and api/app.py checks it before and after. A locked call never gets here.

LangGraph keeps nothing between turns. What a call remembers is in `Closing`, one per call.
"""
import os
from datetime import datetime, time, timedelta
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from lucent import llm, tickets
from lucent.tickets import NONE, Offer

STUCK_LIMIT = 4         # replies in a row that reach no new step before Ava offers a call from a person

# The graph sees the borrower's words. LangSmith tracing would send them off the laptop, so it stays off
# whatever the environment says.
for name in ("LANGSMITH_TRACING", "LANGSMITH_TRACING_V2", "LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2"):
    os.environ[name] = "false"


class Turn(TypedDict, total=False):
    said: str
    asked: str              # Ava's last line
    now: datetime
    amount: int             # what is overdue, as read back
    latest_days: int        # how far off the latest pay date is
    may_ask: bool           # False when the tone says not to ask for money
    may_offer_date: bool    # False unless the action is to carry on: a deadline is pressure
    offered: bool           # the latest date has been offered on this call
    reached: frozenset      # the steps this call has reached: "ask_day", "last_date", "read_back"
    stuck: int              # replies in a row, before this one, that reached no new step
    person_offered: bool    # Ava has offered a call from a person: once a call
    offer: Offer | None     # read back, not answered yet
    wants_day: bool         # they will pay, but have not said when
    kind: str               # from sort: the ticket type, or "none"
    words: str
    close: datetime | None
    line: str | None        # out: what Ava says, or None to let the reply model talk
    ticket: Offer | None    # out: the offer they just agreed to
    keep: Offer | None      # out: the offer still waiting for a yes
    ask_again: bool         # out: the day is still missing
    step: str | None        # out: the step this reply reached


def latest_day(now, days):
    return (now + timedelta(days=days)).date()


def wants_longer(t):
    """A pay day past the latest date, or more time without naming a day inside it."""
    if t["kind"] == "promise":
        return t["close"].date() > latest_day(t["now"], t["latest_days"])
    if t["kind"] != "extension":
        return False
    day = tickets.when(t["words"], t["now"])
    return day is None or day.date() > latest_day(t["now"], t["latest_days"])


def circling(t):
    return t["stuck"] + 1 >= STUCK_LIMIT and not t["person_offered"]


# ---- the edges ----

def from_listen(t):
    offer, said, now = t["offer"], t["said"], t["now"]
    if offer and tickets.says_yes(said, offer, now):
        # a yes to something else, such as "are you still there?", does not count
        return "agreed" if t["asked"] == offer.line else "read_again"
    if offer and not offer.latest and tickets.says_no(said) and tickets.when(said, now) is None:
        return "not_noted"
    return "sort"


def from_sort(t):
    if t["kind"] == NONE or t["close"] is None:     # nothing to read back
        end = "ask_day" if t["kind"] != NONE and t["may_ask"] else "talk"
        new_step = end == "ask_day" and end not in t["reached"]
        return "offer_person" if circling(t) and not new_step else end
    if wants_longer(t) and t["may_offer_date"] and not t["offered"]:
        return "last_date"
    return "read_back"


# ---- the boxes ----

def sort(t):
    said, offer, now = t["said"], t["offer"], t["now"]
    if offer and offer.latest and tickets.says_no(said) and tickets.when(said, now) is None:
        return {"said": offer.said, "kind": "extension", "words": "",       # the ticket keeps what they asked
                "close": tickets.close_by("extension", "", now)}
    kind, words = tickets.sort(said, "" if offer else t["asked"])
    if tickets.when(said, now):         # only another day: it belongs to what was being discussed
        if offer and kind == NONE:
            kind, words = offer.kind, said
        elif t["wants_day"] and kind in (NONE, "extension"):
            kind, words = "promise", said
    return {"kind": kind, "words": words,
            "close": None if kind == NONE else tickets.close_by(kind, words, now)}


def last_date(t):
    close = datetime.combine(latest_day(t["now"], t["latest_days"]), time(23, 59))
    line = tickets.LATEST.format(day=tickets.spoken(close, t["now"]), amount=t["amount"])
    offer = Offer("promise", t["said"], close, line, latest=True)
    return {"line": line, "keep": offer, "offered": True, "step": "last_date"}


def read_back(t):
    """What they asked for, read back. Past the latest date a person decides; "more time" up to a day
    inside it is a pay date."""
    kind, close = t["kind"], t["close"]
    if kind == "promise" and wants_longer(t):
        kind = "extension"
    elif kind == "extension" and t["may_offer_date"] and not wants_longer(t):
        kind = "promise"
    if kind != t["kind"]:
        close = tickets.close_by(kind, t["words"], t["now"])
    offer = Offer(kind, t["said"], close, tickets.read_back(kind, close, t["now"], t["amount"]))
    return {"line": offer.line, "keep": offer, "step": "read_back"}


def offer_person(t):
    """The call is going nowhere. A ticket for a person, never a hand-off: the words cannot cause one."""
    close = tickets.close_by("person", "", t["now"])
    line = tickets.CIRCLING.format(day=tickets.spoken(close, t["now"]))
    return {"line": line, "keep": Offer("person", t["said"], close, line), "person_offered": True}


BOXES = {
    "listen": lambda t: {},
    "agreed": lambda t: {"ticket": t["offer"]},
    "read_again": lambda t: {"line": t["offer"].line, "keep": t["offer"]},
    "not_noted": lambda t: {"line": tickets.NOT_NOTED},
    "sort": sort,
    "talk": lambda t: {"line": None},
    "ask_day": lambda t: {"line": tickets.WHICH_DAY, "ask_again": True, "step": "ask_day"},
    "last_date": last_date,
    "read_back": read_back,
    "offer_person": offer_person,
}
ENDS = ("agreed", "read_again", "not_noted", "talk", "ask_day", "last_date", "read_back", "offer_person")


def _build():
    g = StateGraph(Turn)
    for name, box in BOXES.items():
        g.add_node(name, box)
    g.add_edge(START, "listen")
    g.add_conditional_edges("listen", from_listen, ["agreed", "read_again", "not_noted", "sort"])
    g.add_conditional_edges("sort", from_sort, ["talk", "ask_day", "last_date", "read_back", "offer_person"])
    for name in ENDS:
        g.add_edge(name, END)
    return g.compile()


GRAPH = _build()


class Closing:
    """One per call. Turns what the borrower says into a ticket they agreed to."""

    def __init__(self, amount=llm.OVERDUE, latest_days=llm.LATEST_DAYS):
        self.amount, self.latest_days = amount, latest_days
        self.offer = None           # read back, not answered yet
        self.wants_day = False      # they will pay, but have not said when
        self.offered = False        # the latest date has been offered: once a call
        self.reached, self.stuck = frozenset(), 0       # steps reached, and replies since the last new one
        self.person_offered = False

    def hear(self, said, asked, may_ask, now, may_offer_date=False):
        """asked: Ava's last line. may_ask: False when the tone says not to ask for money.
        may_offer_date: True when the action is to carry on, so the latest date is not pressure.
        -> (her next line, or None to let the reply model talk; the offer they just agreed to, or None)"""
        offer, wants_day = self.offer, self.wants_day
        self.offer, self.wants_day = None, False       # forgotten even if the model cannot be reached
        out = GRAPH.invoke({"said": said, "asked": asked, "may_ask": may_ask, "now": now, "amount": self.amount, "latest_days": self.latest_days,
                            "offer": offer, "wants_day": wants_day,
                            "may_offer_date": may_offer_date, "offered": self.offered,
                            "reached": self.reached, "stuck": self.stuck, "person_offered": self.person_offered})
        self.offered, self.person_offered = out["offered"], out["person_offered"]
        step = out.get("step")
        if step and step not in self.reached:
            self.reached, self.stuck = self.reached | {step}, 0
        else:
            self.stuck += 1
        self.offer, self.wants_day = out.get("keep"), out.get("ask_again", False)
        return out.get("line"), out.get("ticket")
