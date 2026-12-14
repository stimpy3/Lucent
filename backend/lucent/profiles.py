"""The made-up borrowers the live call can ring, and what their profile says about them.

The rows are written here and copied into the database at each start (store.seed_borrowers). Nothing
here sees a word anyone says: the decision matrix may read a profile, never a transcript.
"""
from dataclasses import dataclass

SENIOR_AGE = 60
UNLIKELY_BROKEN = 2         # broken promises that make someone unlikely to pay on time
UNLIKELY_LATEST_DAYS = 5    # their latest pay date, in place of llm.LATEST_DAYS
SENIOR_SPEED = 0.85         # of every tone's speed
SLOWEST = 0.75
HNI_ON = False              # 14 Dec: the HNI rules are kept but switched off
HNI_TENSE_S = 5             # tense speaking seconds in a row before an HNI gets a person


@dataclass(frozen=True)
class Borrower:
    borrower_id: str
    name: str
    age: int
    city: str
    loan_type: str
    emi: int
    overdue: int
    days_late: int
    broken_promises: int
    segment: str                # "retail" or "hni"
    vulnerable: bool
    greeting: str               # keeps "Is this a good time": an open ticket is mentioned before it
    notes: str                  # instructions for the reply model; no history, so it cannot repeat it
    history: list               # earlier contacts, newest first: {"date", "summary"}. For the screen only


def _greeting(name, about):
    return f"Hello {name}, this is Ava calling about {about}. This call is assisted by AI. Is this a good time to talk?"


BORROWERS = (
    Borrower("priya", "Priya Sharma", 34, "Jaipur", "home loan", 42000, 42000, 12, 0, "hni", False,
             _greeting("Priya Sharma", "your home loan. It is just a short reminder"),
             "Be brief and courteous: this is only a reminder. Ask which day they can pay.",
             [{"date": "2 Nov", "summary": "Paid on time."},
              {"date": "14 Jun", "summary": "Asked for a new statement; sent the same day."}]),
    Borrower("rahul", "Rahul Verma", 29, "Pune", "personal loan", 8400, 16800, 41, 2, "retail", False,
             _greeting("Rahul Verma", "your personal loan, which is 41 days overdue"),
             "Be direct and polite. Ask for the day they will pay the full amount.",
             [{"date": "28 Nov", "summary": "Promised to pay by 3 December. Not paid."},
              {"date": "6 Nov", "summary": "Promised to pay after salary day. Not paid."},
              {"date": "20 Oct", "summary": "Reminder about the first missed instalment."}]),
    Borrower("suresh", "Suresh Patil", 63, "Nashik", "tractor loan", 11500, 34500, 92, 0, "retail", True,
             _greeting("Suresh Patil", "your tractor loan. There is no hurry at all"),
             "Speak simply and patiently, one thing at a time. Offer smaller instalments before anything else. "
             "Never press for a date.",
             [{"date": "1 Dec", "summary": "Said the harvest failed. Recorded as vulnerable."},
              {"date": "12 Oct", "summary": "Instalment missed for the first time in three years."}]),
)

TRAITS = {          # id -> label shown
    "senior": "Senior citizen",
    "unlikely": "Unlikely to pay on time",
    "hni": "HNI",
    "vulnerable": "Vulnerable",
}


def table():
    """The traits for the Matrix screen: (trait, from which stored fact, what it changes)."""
    return [{"trait": TRAITS[name], "from": found, "changes": changed} for name, found, changed in (
        ("senior", f"Age {SENIOR_AGE} or more", f"Every tone at {SENIOR_SPEED:.0%} of the pace, never under {SLOWEST}"),
        ("unlikely", f"{UNLIKELY_BROKEN} or more broken promises",
         f"Firm once pressure is allowed, to the point before. Latest pay date {UNLIKELY_LATEST_DAYS} days"),
        ("hni", "Priority segment",
         ("" if HNI_ON else "Switched off. ")
         + f"A person after {HNI_TENSE_S} tense seconds in a row. Respectful, unhurried"),
        ("vulnerable", "Recorded on the borrower",
         "Never pressure, not asked for a pay day, no pay-by date. Wins over anything that asks harder"))]


def traits(b):
    """Each worked out from stored facts, so it can be explained."""
    return [name for name, on in (("senior", b.age >= SENIOR_AGE), ("unlikely", b.broken_promises >= UNLIKELY_BROKEN),
                                  ("hni", HNI_ON and b.segment == "hni"), ("vulnerable", b.vulnerable)) if on]


def changes(b):
    """What the matrix does differently for them, one line each, for the screen."""
    found = traits(b)
    if not found:
        return []
    out = []
    if "senior" in found:
        out.append(f"Ava speaks at {SENIOR_SPEED:.0%} of the usual pace, in simple words, one thing at a time.")
    if "vulnerable" in found:           # wins over everything that asks harder
        return [*out, "Never pressured, not asked for a pay day, and offered no pay-by date."]
    if "unlikely" in found:
        out.append("Once pressure is allowed, Ava is firm: a date and the full amount, asked again if avoided.")
        out.append(f"Latest pay date: {UNLIKELY_LATEST_DAYS} days.")
    if "hni" in found:
        out.append("Ava is respectful and unhurried.")
        out.append(f"Handed to a person after {HNI_TENSE_S} tense seconds in a row.")
    return out
