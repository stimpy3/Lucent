"""What Ava says next (lucent/dialog.py): the model's label picks the line, the latch limits it."""
import itertools

import pytest

from lucent.agent import LABELS
from lucent.dialog import LINES, Dialog

OPEN = ["continue", "hand off to a human", "offer restructuring", "slow down and empathise"]
PUSHABLE = OPEN + ["push for payment today", "warn about consequences"]


def reply(dialog=None, text="", lang="en", state="calm", action="continue", allowed=OPEN, latched=False,
          pressure=False, label=None):
    return (dialog or Dialog()).reply(text, lang, state, action, allowed, latched, pressure, label)


def test_a_locked_call_only_hands_off():
    assert reply(text="yes", label="yes", latched=True)["line"] == "handoff_en"


def test_asking_for_a_person_hands_off_for_the_rest_of_the_call():
    d = Dialog()
    assert reply(d, "let me talk to a human", label="person")["line"] == "handoff_en"
    assert reply(d, "yes okay", label="yes", allowed=PUSHABLE, pressure=True)["line"] == "handoff_en"


def test_no_word_decides_anything_without_a_label():
    """13 Dec voice test: "not Friday" was thanked as agreement because a keyword saw "Friday"."""
    for words in ("not Friday", "I will pay on Friday", "stop", "yes", "I have no money"):
        assert reply(text=words)["line"] == "ask_date_en"
    assert reply(text="")["line"] == "repeat_en"


def test_pressure_is_refused_unless_the_latch_allows_it():
    r = reply(text="hmm", pressure=True)
    assert r["refused"] and r["line"] != "push_en"
    assert reply(text="hmm", allowed=PUSHABLE, pressure=True)["line"] == "push_en"
    assert reply(text="no", label="no", allowed=PUSHABLE, pressure=True)["line"] != "push_en"


def test_a_stressed_voice_is_met_with_empathy_whatever_the_words_say():
    assert reply(text="yes sure", label="yes", state="stressed")["line"] == "empathise_en"


def test_an_angry_voice_gets_a_plan_once_the_ladder_reaches_it():
    assert reply(text="hmm", state="angry", action="slow down and empathise")["line"] == "empathise_en"
    assert reply(text="hmm", state="angry", action="offer restructuring")["line"] == "restructure_en"
    assert reply(text="hmm", state=None, action="offer restructuring")["line"] == "empathise_en"   # unsure


def test_a_refusal_gets_a_plan_and_a_yes_is_thanked():
    assert reply(text="पैसे नहीं हैं", label="no", lang="hi")["line"] == "restructure_hi"
    assert reply(text="ठीक है", label="yes", lang="hi")["line"] == "thank_hi"


def test_no_pressure_line_is_ever_chosen_when_not_allowed():
    states = ["calm", "angry", "distressed", "stressed", "resigned", None]
    said = [("", None), ("something", None), *[("something", label) for label in LABELS]]
    for (text, label), lang, state, latched, pressure, allowed in itertools.product(
            said, ["hi", "en"], states, [False, True], [False, True], [OPEN, PUSHABLE, []]):
        line = reply(text=text, label=label, lang=lang, state=state, allowed=allowed, latched=latched,
                     pressure=pressure)["line"]
        assert line in LINES
        if latched or "push for payment today" not in allowed or state != "calm":
            assert LINES[line]["action"] != "push for payment today"
        if latched:
            assert LINES[line]["action"] == "hand off to a human"


def test_every_line_has_both_languages():
    ids = {i.rsplit("_", 1)[0] for i in LINES}
    assert all(f"{i}_{lang}" in LINES for i in ids for lang in ("hi", "en"))
