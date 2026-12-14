"""40 things a borrower might say, with the ticket each should become. Not run by pytest: it needs Ollama.

    python -m tests.ticket_sentences

We wrote the sentences before the prompt was settled, and none of them is in it. Do not tune the
prompt on them: write new ones first. They are typed, not heard, so real speech will do worse.
"""
import time
from datetime import datetime

from lucent.tickets import close_by, sort

NOW = datetime(2026, 12, 14, 10, 0)     # a Monday
ASKED = "Which day could you pay it?"

# (what Ava said before, the borrower's words, the type, when to close it: checked for the two types that use it)
SENTENCES = [
    ("", "I'll clear it on Wednesday.", "promise", "2026-12-16 23:59"),
    ("", "Okay, I can send you the full amount the day after tomorrow.", "promise", "2026-12-16 23:59"),
    ("", "I get my wages on the 28th, so I will pay that same day.", "promise", "2026-12-28 23:59"),
    ("", "Let me do it tonight once I get home.", "promise", "2026-12-14 23:59"),
    (ASKED, "Saturday.", "promise", "2026-12-19 23:59"),
    (ASKED, "Maybe by the end of this month.", "promise", "2026-12-31 23:59"),
    ("", "I will definitely pay, just give me a moment to check my account.", "promise", None),
    ("", "I'm at work right now, could you ring me in two hours?", "call_back", "2026-12-14 12:00"),
    ("", "Please phone me again after 6 p.m.", "call_back", "2026-12-14 18:00"),
    ("", "I am on the train and cannot hear you, call later.", "call_back", "2026-12-15 11:00"),
    ("Is this a good time to talk?", "No, it is not. Call me on Thursday morning.", "call_back", "2026-12-17 10:00"),
    ("", "Can we speak in 45 minutes? I am feeding my son.", "call_back", "2026-12-14 10:45"),
    ("", "I don't want to talk to a machine, get me a real person.", "person", None),
    ("", "Can I speak with your manager?", "person", None),
    ("", "Is there anybody from the bank I can talk to about this?", "person", None),
    ("", "Could you push the due date by two weeks?", "extension", None),
    ("", "I need until the tenth of next month.", "extension", None),
    ("", "Is it possible to pay a bit later than usual this time?", "extension", None),
    ("", "Just give me some more days, please.", "extension", None),
    ("", "The shop has been closed since October and nothing is coming in.", "smaller_instalments", None),
    ("", "I can manage maybe a thousand a month, not more.", "smaller_instalments", None),
    ("", "Can we break it up into smaller amounts?", "smaller_instalments", None),
    ("", "My wife has had surgery and all our savings are gone.", "smaller_instalments", None),
    ("", "But I have paid this, I have the receipt with me.", "already_paid", None),
    ("", "It went out of my account on Saturday.", "already_paid", None),
    ("", "I did the transfer through UPI two days ago.", "already_paid", None),
    ("", "Why does it say five thousand? My instalment is three thousand.", "dispute", None),
    ("", "I never signed up for any loan with you.", "dispute", None),
    ("", "Your agent came to my house and shouted at my parents, this is not acceptable.", "dispute", None),
    ("", "Sorry, nobody by that name lives here.", "wrong_person", None),
    ("", "I think you dialled the wrong person, I have no loan.", "wrong_person", None),
    ("", "I'm not paying you a single rupee.", "refused", None),
    ("", "Do whatever you want, I won't be paying this.", "refused", None),
    ("Is this a good time to talk?", "Yes, tell me.", "none", None),
    ("", "Who am I speaking to?", "none", None),
    ("", "Can you repeat that please?", "none", None),
    ("", "What happens if I am late?", "none", None),
    ("", "Hmm, let me think.", "none", None),
    ("", "Which loan is this about?", "none", None),
    ("", "Good morning, Ava.", "none", None),
]

if __name__ == "__main__":
    types, dates, started = 0, 0, time.perf_counter()
    for asked, said, want, at in SENTENCES:
        got, words = sort(said, asked)
        types += got == want
        line = "" if got == want else f"WRONG TYPE, wanted {want}"
        if want in ("promise", "call_back"):
            closing = close_by(want, words, NOW)
            right = (closing and f"{closing:%Y-%m-%d %H:%M}") == at
            dates += right
            line += "" if right else f" WRONG DATE {closing}, wanted {at}"
        print(f"{got:20} {words!r:28} {said} {line}")
    dated = sum(want in ("promise", "call_back") for _, _, want, _ in SENTENCES)
    each = (time.perf_counter() - started) / len(SENTENCES)
    print(f"\nType right: {types} of {len(SENTENCES)}. Closing date right: {dates} of {dated}. {each:.2f} s each.")
