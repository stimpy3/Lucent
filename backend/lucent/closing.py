"""How a call ends: an agreed date, the lender's latest date, or a person.

Runs after lucent/dialog.py and can only make Ava gentler or end the call: a handoff is never undone,
nothing is offered unless the voice reads calm, and a vulnerable borrower hears no date and no amount.
The date limit comes from the customer record (customers.json), never from a language model. Every line
here is fixed text, so no model words a deadline.
"""
import json
from datetime import date, timedelta
from pathlib import Path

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


def decide(label, day, *, state, vulnerable, asked, offered, gentle_said, agreed_words, today, latest):
    """label: agent.judge on their reply (None if unknown). day: the date they offered, or None.
    asked: the date Ava's last payment question proposed. offered: the latest date has been said.
    agreed_words: the keyword matcher heard yes. Returns (move, date, why), or None to keep dialog's line.
    Call only when dialog's line is not already a handoff."""
    if vulnerable:
        if gentle_said and (label == "yes" or agreed_words):
            return "refused", None, "vulnerable borrower asked for a colleague"
        return "gentle", None, "vulnerable borrower: no date, no amount"
    if state != "calm" or label is None:
        return None
    if label == "yes":
        day = asked
        if day is None:
            return "ask_date", None, "they agreed, but no date yet"
    beyond = day is not None and latest is not None and day > latest
    if label in ("yes", "date") and day is not None and day >= today and not beyond:
        return "confirm", day, "they agreed to a date"
    if label == "no" and offered:
        return "refused", None, "refused the latest date"
    if (label == "later" or beyond) and latest is not None and latest >= today:
        if offered:
            return "refused", None, "refused the latest date"
        return "lastdate", latest, "they want more time: the latest date on record"
    return None
