"""What a call ends in: the ticket types, which one the borrower's words ask for, and when to close it.

The small model only names the type and copies the words for a day or time. Everything else is decided
here. Words can open a ticket; they never reach the scores, the tone or the handoff.
"""
import json
import re
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from lucent import llm


@dataclass(frozen=True)
class Type:
    id: str
    label: str
    says: str               # what the model is told; empty = never chosen from words
    next: str
    person: bool            # a person has to act on it
    days: int | None        # close this many days from now; None = only the borrower can name the day
    at: time = time(19)


TYPES = {t.id: t for t in (
    Type("promise", "Pay by date", "will pay", "check the payment", False, None),
    Type("call_back", "Call back", "busy now, or wants a call at another time", "Ava calls", False, 1, time(11)),
    Type("person", "Call from a person", "wants to talk to a human or a manager", "a person calls", True, 1),
    Type("extension", "Extension", "wants more time or a later due date", "a person decides", True, 2),
    Type("smaller_instalments", "Smaller instalments", "cannot afford it: no work, illness, or wants to pay in parts",
         "a person decides", True, 2),
    Type("already_paid", "Already paid", "says the money was already paid", "check the records", True, 2),
    Type("dispute", "Dispute or complaint", "says the amount or the loan is wrong, or complains about us",
         "a person investigates", True, 7),
    Type("wrong_person", "Wrong person", "is not the borrower, or wrong number", "fix the contact details", True, 2),
    Type("refused", "Refused", "says they will not pay", "a person decides", True, 7),
    Type("handed_off", "Handed off", "", "a person takes over", True, 0),
    Type("no_outcome", "No outcome", "", "Ava calls", False, 1, time(11)),
)}
NONE = "none"

SPOKEN = {t.id: t.says for t in TYPES.values() if t.says} | {
    NONE: "anything else: a greeting, a question, yes, no, or not clear yet"}
PROMPT = "Sort what a borrower said on a loan call. Types:\n" + "\n".join(
    f"- {name}: {says}" for name, says in SPOKEN.items()) + """
when: copy their words for a day or time, or leave it empty.
Examples:
"I will pay on Tuesday" -> {"type": "promise", "when": "on Tuesday"}
"Call me after two hours" -> {"type": "call_back", "when": "after two hours"}
"Let me talk to a human" -> {"type": "person", "when": ""}
"Give me one more week" -> {"type": "extension", "when": "one more week"}
"I have no work now" -> {"type": "smaller_instalments", "when": ""}
"I sent it yesterday" -> {"type": "already_paid", "when": "yesterday"}
"This is not my loan" -> {"type": "dispute", "when": ""}
"He does not live here" -> {"type": "wrong_person", "when": ""}
"I will not pay" -> {"type": "refused", "when": ""}
"Hi, yes?" -> {"type": "none", "when": ""}
"How much is it?" -> {"type": "none", "when": ""}"""
SHAPE = {"type": "object", "required": ["type", "when"], "properties": {
    "type": {"type": "string", "enum": list(SPOKEN)}, "when": {"type": "string"}}}


def sort(said, asked=""):
    """The borrower's words, and Ava's line before them -> (type or "none", their words for a day or time)."""
    content = f'Ava asked: "{asked}"\nThe borrower answered: "{said}"' if asked else f'"{said}"'
    try:
        answer = json.loads(llm.ask(PROMPT, [{"role": "user", "content": content}], temperature=0, shape=SHAPE))
        kind, words = answer["type"], answer["when"].strip(" .\"'")
    except (ValueError, KeyError):      # cut off half-way: nothing was sorted
        return NONE, ""
    return kind, words if words.lower() in said.lower() else ""     # never a day they did not say


# ---------------------------------------------------------------- days and times

UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
ORDINALS = ("zeroth first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth "
            "fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth").split()
NUMBERS = {word: n for words in (UNITS, ORDINALS) for n, word in enumerate(words)} | {
    "a": 1, "an": 1, "couple": 2, "few": 3, "twenty": 20, "twentieth": 20, "thirty": 30, "thirtieth": 30,
    "forty": 40, "fifty": 50}
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
PARTS = {"morning": 10, "noon": 12, "afternoon": 14, "evening": 18, "tonight": 18, "night": 19}


def _digits(text):
    """"the twenty fifth, at eleven" -> "the 25 , at 11", so that one set of patterns is enough."""
    text = re.sub(r"\b([ap])\.?\s?m\b\.?", r"\1m", text.lower())
    text = re.sub(r"(\d+)(?:st|nd|rd|th)\b", r"\1", text)
    text = re.sub(r"\bhalf an hour\b", "30 minutes", text)
    text = re.sub(r"\ba (couple|few)(?: of)?\b", r"\1", text)
    text = re.sub(r"[a-z]+", lambda m: str(NUMBERS.get(m[0], m[0])), text)
    return re.sub(r"\b([2-5]0)[\s-]([1-9])\b", lambda m: str(int(m[1]) + int(m[2])), text)


def _date(year, month, day):
    """The day in that month, or the month's last day if it is shorter."""
    first_of_next = datetime(year + month // 12, month % 12 + 1, 1)
    return min(datetime(year, month, 1) + timedelta(days=day - 1), first_of_next - timedelta(days=1))


def when(words, now, at=time(11)):
    """"on Friday", "in 30 minutes", "the twentieth at five" -> the moment after `now`, or None if unknown.
    `at` is used when they give a day but no time."""
    text = _digits(words)
    if re.search(r"\b(ago|last|yesterday)\b", text):
        return None
    ahead = re.search(r"\b(\d{1,3}) (?:more )?(minute|min|hour|day|week|month)s?\b", text)
    if ahead and ahead[2] in ("minute", "min", "hour"):
        return now + timedelta(**{"hours" if ahead[2] == "hour" else "minutes": int(ahead[1])})

    day = None
    month = re.search(rf"\b({'|'.join(MONTHS)})(?:[a-z]*)\b", text)
    number = re.search(r"\b(?:the|on|by|until|till) (\d\d?)\b(?! ?[ap]m|:| time)", text)
    weekday = next((i for i, name in enumerate(DAYS) if name in text), None)
    if ahead:
        n = int(ahead[1])
        day = _date(now.year + (now.month - 1 + n) // 12, (now.month - 1 + n) % 12 + 1, now.day) \
            if ahead[2] == "month" else now + timedelta(days=n * (7 if ahead[2] == "week" else 1))
    elif "day after tomorrow" in text:
        day = now + timedelta(days=2)
    elif "tomorrow" in text:
        day = now + timedelta(days=1)
    elif weekday is not None:
        day = now + timedelta(days=(weekday - now.weekday()) % 7 or 7)
    elif month and (near := re.search(r"\b(\d\d?)\b", text)) and 1 <= int(near[1]) <= 31:
        m = MONTHS.index(month[1]) + 1
        day = _date(now.year, m, int(near[1]))
        if day.date() < now.date():
            day = _date(now.year + 1, m, int(near[1]))
    elif re.search(r"\bmonth.?end\b|\bend of (the|this) month\b", text):
        day = _date(now.year, now.month, 31)
    elif number and 1 <= int(number[1]) <= 31:
        later = "next month" in text or int(number[1]) < now.day
        day = _date(now.year + (now.month == 12 and later), now.month % 12 + 1 if later else now.month, int(number[1]))
    elif "next week" in text:
        day = now + timedelta(days=7)
    elif "next month" in text:
        day = _date(now.year + now.month // 12, now.month % 12 + 1, now.day)
    elif "today" in text:
        day = now

    part = next((name for name in PARTS if name in text), None)
    hour = re.search(r"\b(?:at|after|around|by) (\d\d?)(?::(\d\d))?\b|\b(\d\d?)(?::(\d\d))? ?(?=[ap]m|o'?clock)"
                     r"|\b(\d\d?):(\d\d)\b", text)
    if hour and not (number and hour.start() == number.start() and "am" not in text and "pm" not in text):
        h, m = int(hour[1] or hour[3] or hour[5]), int(hour[2] or hour[4] or hour[6] or 0)
        if h > 23 or m > 59:
            return None
        late = re.search(r"\d ?pm\b", text) or part in ("afternoon", "evening", "tonight", "night")
        early = re.search(r"\d ?am\b", text) or part == "morning"
        if h < 12 and (late or (h < 8 and not early)):      # "at five" is the afternoon
            h += 12
        at = time(0 if h == 12 and early else h, m)
    elif part:
        at = time(PARTS[part])
    elif day is None:
        return None
    moment = datetime.combine(day or now, at)
    return moment if day or moment > now else moment + timedelta(days=1)


def close_by(kind, words, now):
    """When a ticket should be closed, or None if the borrower still has to say the day."""
    t = TYPES[kind]
    if kind == "promise":
        day = when(words, now)
        return day and datetime.combine(day, time(23, 59))
    if kind == "call_back" and (asked := when(words, now, t.at)):
        return asked        # their own time is kept, even outside calling hours
    moment = datetime.combine(now + timedelta(days=t.days), t.at)
    return moment if moment > now else moment + timedelta(days=1)


def needs_person(kind, state, red_flag=None):
    """A person has to act on it, or the borrower did not sound well enough for their word to be firm."""
    return TYPES[kind].person or state in ("distressed", "resigned") or red_flag is not None


# ---------------------------------------------------------------- made-up tickets for the page

# (borrower, amount, type, their words, how they sounded, made this many hours ago, closed).
# The first two belong to the sample chats.
SAMPLES = [
    ("Rohan Mehta", 5000, "promise", "My salary comes on Thursday, so Friday works.", "calm", 0, False),
    ("Meera Nair", 8200, "handed_off", "I just… I do not know what to do any more.", "distressed", 0, False),
    ("Arjun Rao", 3500, "call_back", "I am driving, call me in 30 minutes.", "calm", 26, False),
    ("Kavita Joshi", 6400, "promise", "I will pay today, once I am home.", "calm", 0, False),
    ("Imran Shaikh", 12000, "extension", "Can I get ten more days?", "stressed", 20, False),
    ("Divya Pillai", 2750, "already_paid", "I paid this last week.", "angry", 72, True),
]


def samples(now):
    """The made-up tickets, with dates around `now`, as rows for the database."""
    for number, (name, amount, kind, words, state, hours, closed) in enumerate(SAMPLES, 1):
        made = now - timedelta(hours=hours)
        status = "closed" if closed else "needs person" if needs_person(kind, state) else "open"
        day = "Friday" if number == 1 else words
        yield {"number": number, "borrower_name": name, "amount": amount, "type": kind, "words": words,
               "state": state, "status": status, "made": made, "close_by": close_by(kind, day, made)}
