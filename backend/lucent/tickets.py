"""What a saved call ends in: one ticket, so whoever follows up knows what to do next.

A ticket is a note on a list. Nothing is dialled or sent from it.
"""
from datetime import datetime, time, timedelta

# type -> (label shown, what happens next, a person has to act on it)
TYPES = {
    "promise": ("Pay by date", "check the payment", False),
    "handed_off": ("Handed off", "a person takes over", True),
    "not_agreed": ("Not agreed", "decide who follows up", False),
    "call_back": ("Call back", "call them tomorrow", False),
}
# how a call ended (closing.ENDING, or a handoff) -> ticket type
ENDED = {"agreed to pay": "promise", "not agreed": "not_agreed", "asked for a call back": "call_back"}


def kind_of(outcome):
    if outcome and outcome.startswith("handed to a person"):
        return "handed_off"
    return ENDED.get(outcome, "not_agreed")


def close_by(kind, agreed, now):
    """When the ticket is due: the day they agreed to, now for a handoff, else 11 tomorrow."""
    if kind == "promise" and agreed:
        return datetime.combine(agreed, time(23, 59))
    if kind == "handed_off":
        return now
    return datetime.combine(now.date() + timedelta(days=1), time(11))


def shown(ticket):
    """A stored ticket with the names the screens use."""
    label, after, _ = TYPES.get(ticket["type"], (ticket["type"], "", False))
    return {**ticket, "label": label, "next": after}
