"""The made-up borrowers the live call can ring, and what their profile says about them.

The rows are written here and copied into the database at each start (store.seed_borrowers). Nothing
here sees a word anyone says: the decision matrix may read a profile, never a transcript.
"""
from dataclasses import dataclass

UNLIKELY_BROKEN = 2         # broken promises that make someone unlikely to pay on time
UNLIKELY_LATEST_DAYS = 5    # their latest pay date, in place of closing.LATEST_DAYS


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
    Borrower("rahul", "Rahul Verma", 29, "Pune", "personal loan", 8400, 16800, 41, 2, "retail", False,
             _greeting("Rahul Verma", "your personal loan, which is 41 days overdue"),
             "Be direct and polite. Ask for the day they will pay the full amount.",
             [{"date": "28 Nov", "summary": "Promised to pay by 3 December. Not paid."},
              {"date": "6 Nov", "summary": "Promised to pay after salary day. Not paid."},
              {"date": "20 Oct", "summary": "Reminder about the first missed instalment."}]),
    Borrower("suresh", "Suresh Patil", 63, "Nashik", "tractor loan", 11500, 34500, 92, 0, "retail", False,
             _greeting("Suresh Patil", "your tractor loan"),
             "Be polite and plain. Ask which day they can pay.",
             [{"date": "1 Dec", "summary": "Said the harvest failed."},
              {"date": "12 Oct", "summary": "Instalment missed for the first time in three years."}]),
)

TRAITS = {"unlikely": "Unlikely to pay on time"}      # id -> label shown


def traits(b):
    """Worked out from stored facts, so it can be explained. Vulnerability is not a label: a call that shows it is
    handed to a person, and the open ticket stops further calls."""
    return ["unlikely"] if b.broken_promises >= UNLIKELY_BROKEN else []


def changes(b):
    """What is done differently for them, one line each, for the screen."""
    return [f"Latest pay date: {UNLIKELY_LATEST_DAYS} days.", "Ava is firmer once pressure is allowed."] if traits(b) else []
