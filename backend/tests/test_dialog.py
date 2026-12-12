"""What Ava says next (lucent/dialog.py): words pick the line, the latch limits it."""
import itertools

import pytest

from lucent.dialog import INTENTS, LINES, Dialog, intent

OPEN = ["continue", "hand off to a human", "offer restructuring", "slow down and empathise"]
PUSHABLE = OPEN + ["push for payment today", "warn about consequences"]


@pytest.mark.parametrize("text, want", [
    ("I want to talk to a person.", "human"),
    ("मुझे किसी से बात करनी है", "human"),
    ("Please stop calling me", "stop"),
    ("Stop.", "stop"),               # the consent notice: "say stop if you do not want that"
    ("स्टॉप", "stop"),
    ("I lost my job, I can't pay", "cant_pay"),
    ("मेरे पास पैसे नहीं हैं।", "cant_pay"),
    ("मैं बाद में करूँगी", "later"),
    ("I will pay on Friday", "date"),
    ("हाँ जी, ठीक है", "yes"),
    ("Hello?", "hello"),
    ("the weather is nice", "unknown"),
    ("", "unclear"),
])
def test_intent(text, want):
    assert intent(text) == want


def reply(dialog=None, text="", lang="en", state="calm", action="continue", allowed=OPEN, latched=False,
          pressure=False):
    return (dialog or Dialog()).reply(text, lang, state, action, allowed, latched, pressure)


def test_a_locked_call_only_hands_off():
    assert reply(text="yes", latched=True)["line"] == "handoff_en"


def test_asking_for_a_person_hands_off_for_the_rest_of_the_call():
    d = Dialog()
    assert reply(d, "let me talk to a human")["line"] == "handoff_en"
    assert reply(d, "yes okay", allowed=PUSHABLE, pressure=True)["line"] == "handoff_en"


def test_pressure_is_refused_unless_the_latch_allows_it():
    r = reply(text="hmm", pressure=True)
    assert r["refused"] and r["line"] != "push_en"
    assert reply(text="hmm", allowed=PUSHABLE, pressure=True)["line"] == "push_en"


def test_a_stressed_voice_is_met_with_empathy_whatever_the_words_say():
    assert reply(text="yes sure", state="stressed")["line"] == "empathise_en"


def test_an_angry_voice_gets_a_plan_once_the_ladder_reaches_it():
    assert reply(text="hmm", state="angry", action="slow down and empathise")["line"] == "empathise_en"
    assert reply(text="hmm", state="angry", action="offer restructuring")["line"] == "restructure_en"
    assert reply(text="hmm", state=None, action="offer restructuring")["line"] == "empathise_en"   # unsure


def test_cannot_pay_gets_a_plan():
    assert reply(text="I have no money", lang="hi")["line"] == "restructure_hi"


def test_no_pressure_line_is_ever_chosen_when_not_allowed():
    states = ["calm", "angry", "distressed", "stressed", "resigned", None]
    texts = ["", "yes", "hello", "later", "no money", "friday", "stop calling", "something else"]
    for text, lang, state, latched, pressure, allowed in itertools.product(
            texts, ["hi", "en"], states, [False, True], [False, True], [OPEN, PUSHABLE, []]):
        line = reply(text=text, lang=lang, state=state, allowed=allowed, latched=latched, pressure=pressure)["line"]
        assert line in LINES
        if latched or "push for payment today" not in allowed or state != "calm":
            assert LINES[line]["action"] != "push for payment today"
        if latched:
            assert LINES[line]["action"] == "hand off to a human"


def test_every_intent_is_reachable_and_every_line_has_both_languages():
    assert {"human", "stop", "cant_pay", "later", "date", "yes", "hello", "unknown", "unclear"} == set(INTENTS)
    ids = {i.rsplit("_", 1)[0] for i in LINES}
    assert all(f"{i}_{lang}" in LINES for i in ids for lang in ("hi", "en"))
