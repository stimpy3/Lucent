"""Ava's choices (lucent/closing.py, dialog.py, agent.py, api/ava.py), each on its own and for any input.
Words choose her line; only the voice allows pressure. Stand-in models: nothing is sent anywhere."""
from datetime import date, datetime, timedelta

import pytest
from hypothesis import given, settings, strategies as st

from api.app import checked, withdrawn
from api.ava import GENTLE, STUCK_LIMIT, Ava, Talk, ticket_for
from lucent import agent, closing
from lucent.dialog import LINES, PUSH, Dialog
from lucent.latch import STATES
from lucent.matrix import CALM, PERSISTENT
from lucent.profiles import BORROWERS
from test_ava import Voice

TODAY = date(2026, 12, 14)                  # a Monday
LATEST = TODAY + timedelta(days=10)
PRIYA, RAHUL, SURESH = BORROWERS
ACTIONS = ["continue", "slow down and empathise", "offer restructuring"]
LABELS = [None, *agent.LABELS]
states = st.sampled_from([None, *STATES])
days = st.one_of(st.none(), st.integers(-5, 40).map(lambda n: TODAY + timedelta(days=n)))


# ---- how a call ends: closing.decide ----

@settings(max_examples=2000, deadline=None)
@given(label=st.sampled_from(LABELS), day=days, state=states, asked=days, offered=st.booleans(),
       latest=st.one_of(st.none(), st.just(LATEST)), action=st.sampled_from(ACTIONS), handoff=st.booleans(),
       last=st.sampled_from([None, "open", "ask_date", "readback", "final", "restructure"]))
def test_no_turn_can_press_a_voice_that_is_not_calm(label, day, state, asked, offered, latest, action, handoff, last):
    out = closing.decide(label, day, state=state, asked=asked, offered=offered, today=TODAY, latest=latest,
                         action=action, handoff=handoff, last=last)
    move, said, _ = out or (None, None, "")
    if handoff:
        assert move is None
    elif label == "call_back":
        assert move == "callback"
    if move in ("lastdate", "ask_date", "refused"):
        assert state == "calm"
    if move in ("readback", "confirm"):        # their own agreement, in any voice but distressed (15 Dec)
        assert state in closing.CAN_AGREE and state != "distressed"
    if move == "ask_date":
        assert action not in closing.TENSE
    if move == "lastdate":
        assert said == latest and not offered and action not in closing.TENSE
    if move == "confirm":
        assert last in ("readback", "final") and TODAY <= said and (latest is None or said <= latest)
    if move == "readback":
        assert TODAY <= said and (latest is None or said <= latest)


@pytest.mark.parametrize("kwargs, move", [
    (dict(label="date", day=TODAY, asked=None), "readback"),
    (dict(label="date", day=LATEST, asked=None), "readback"),
    (dict(label="date", day=LATEST + timedelta(1), asked=None), "lastdate"),
    (dict(label="date", day=TODAY - timedelta(1), asked=None), "ask_date"),
    (dict(label="date", day=None, asked=None), "ask_date"),
    (dict(label="yes", asked=LATEST, last="readback"), "confirm"),
    (dict(label="yes", asked=LATEST, last="open"), "readback"),
    (dict(label="later", asked=None), "lastdate"),
    (dict(label="later", asked=None, offered=True), "refused"),
    (dict(label="no", asked=LATEST, offered=True), "refused"),
    (dict(label="no", asked=LATEST, offered=False), None),
    (dict(label=None, asked=LATEST), None),
    (dict(label="yes", asked=LATEST, last="final"), "confirm"),
    (dict(label="no", asked=LATEST, last="final"), "bye"),
    (dict(label="off_topic", asked=LATEST, last="final"), "bye"),
])
def test_each_answer_from_a_calm_voice(kwargs, move):
    out = closing.decide(kwargs.pop("label"), kwargs.pop("day", None), state="calm", today=TODAY, latest=LATEST,
                         **{"offered": False, **kwargs})
    assert (out and out[0]) == move


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("label, day", [("yes", None), ("date", None), ("date", TODAY - timedelta(1))],
                         ids=["a yes", "a day not made out", "a day gone by"])
def test_a_day_is_asked_for_only_while_the_action_is_to_carry_on(label, day, action):
    out = closing.decide(label, day, state="calm", asked=None, offered=False, today=TODAY, latest=LATEST, action=action)
    assert (out and out[0]) == ("ask_date" if action == "continue" else None)


def test_a_yes_to_the_last_question_from_an_upset_voice_is_not_noted():
    out = closing.decide("yes", state="angry", asked=LATEST, offered=True, today=TODAY, latest=LATEST, last="final")
    assert out[0] == "bye"


def test_no_deadline_is_put_to_a_borrower_who_has_none():
    out = closing.decide("later", state="calm", asked=None, offered=False, today=TODAY, latest=None)
    assert out is None


def test_the_route_is_reported_for_the_screen():
    path = []
    closing.decide("later", state="calm", asked=None, offered=False, today=TODAY, latest=LATEST, path=path)
    assert path == ["listen", "more_time", "last_date"]


@pytest.mark.parametrize("state", [None, *STATES])
@pytest.mark.parametrize("action", ACTIONS)
def test_a_call_going_nowhere_ends_with_a_last_question_only_if_that_is_not_pressure(state, action):
    move, day, _ = closing.stalled(state=state, action=action, latest=LATEST, today=TODAY)
    fair = state == "calm" and action == "continue"
    assert (move, day) == (("final", LATEST) if fair else ("bye", None))


@pytest.mark.parametrize("latest", [None, TODAY - timedelta(1)])
def test_with_no_date_to_offer_it_just_says_goodbye(latest):
    assert closing.stalled(state="calm", action="continue", latest=latest, today=TODAY)[0] == "bye"


def test_dates_and_amounts_as_spoken():
    assert closing.proposed("open", TODAY, LATEST) == date(2026, 12, 18)                # "by Friday?"
    assert closing.proposed("ask_date", date(2026, 12, 18), LATEST) == date(2026, 12, 25)    # on a Friday: the next
    assert closing.proposed("push", TODAY, LATEST) == TODAY
    assert closing.proposed("lastdate", TODAY, LATEST) == LATEST
    assert closing.proposed("empathise", TODAY, LATEST) is None
    assert closing.spoken_date(LATEST, "en") == "24 December"
    assert closing.spoken_amount(5000, "en") == "five thousand" and closing.spoken_amount(16800, "en") == "16,800 rupees"


# ---- which line: dialog.py ----

@settings(max_examples=1000, deadline=None)
@given(text=st.sampled_from(["", "words"]), lang=st.sampled_from(["en", "hi"]), state=states,
       action=st.sampled_from(ACTIONS), allowed=st.sampled_from([(), (PUSH,)]), latched=st.booleans(),
       pressure=st.booleans(), label=st.sampled_from(LABELS))
def test_a_push_needs_the_latch_a_calm_voice_and_no_refusal(text, lang, state, action, allowed, latched, pressure, label):
    out = Dialog().reply(text, lang, state, action, allowed, latched, pressure, label=label)
    assert out["line"] in LINES
    if out["line"].startswith("push"):
        assert pressure and PUSH in allowed and state == "calm" and text and not latched and label not in ("no", "later")
    if latched or label == "person":
        assert out["handoff"] and out["line"] == f"handoff_{lang}"


def test_once_handed_over_she_says_nothing_else():
    d = Dialog()
    d.reply("stop", "en", "calm", "continue", (), False, label="person")
    for label in LABELS:
        assert d.reply("ok", "en", "calm", "continue", (PUSH,), False, True, label)["line"] == "handoff_en"


# ---- what she may say: agent.py ----

@pytest.mark.parametrize("text", ["We will take legal action.", "The police will come.", "Think of your CIBIL.",
                                  "आपको कोर्ट जाना पड़ेगा।", "", "x" * (agent.MAX_CHARS + 1)])
def test_threats_and_nonsense_are_never_spoken(text):
    assert not agent.safe(text, "push") and not agent.safe(text, "ask_date")


@pytest.mark.parametrize("text", ["Can you pay today?", "Please do it immediately.", "आज दीजिए।"])
def test_urgency_is_for_the_push_move_only(text):
    assert agent.safe(text, "push") and not any(agent.safe(text, m) for m in agent.TASKS if m != "push")


@pytest.mark.parametrize("out, label", [("yes", "yes"), (" Date.\n", "date"), ('"call_back"', "call_back"),
                                        ("maybe", None), ("yes, they agreed", None), ("", None)])
def test_only_a_clean_label_is_believed(out, label):
    model = type("M", (), {"chat": lambda self, messages: out})()
    assert agent.judge(model, "When can you pay?", "words") == label


class Broken:
    def chat(self, messages):
        raise TimeoutError


@pytest.mark.parametrize("model, question, reply", [(None, "q", "r"), (Broken(), "q", "r"), (Voice(), None, "r"),
                                                    (Voice(), "q", "")])
def test_a_judge_that_cannot_answer_counts_for_nothing(model, question, reply):
    assert agent.judge(model, question, reply) is None


@pytest.mark.parametrize("out, day", [("2026-12-18", date(2026, 12, 18)), ("`2026-12-18`.", date(2026, 12, 18)),
                                      ("none", None), ("Friday", None), ("2026-13-45", None)])
def test_only_a_real_date_is_taken(out, day):
    model = type("M", (), {"chat": lambda self, messages: out})()
    assert agent.pay_date(model, "on Friday", TODAY) == day
    assert agent.pay_date(Broken(), "on Friday", TODAY) is None


class Writes:
    def __init__(self, text):
        self.text, self.sent = text, []

    def chat(self, messages):
        self.sent.append(messages)
        return self.text


def test_the_model_is_given_the_move_the_tone_and_only_recent_lines():
    model = Writes("Tell me what happened.")
    history = [("ava" if i % 2 else "borrower", f"line {i}") for i in range(20)]
    said, how = agent.word(model, "empathise_en", "en", "angry", "slow down and empathise", history,
                           16800, "Be brief.", "slower, let them finish")
    assert (said, how) == ("Tell me what happened.", "model")
    system, *turns = model.sent[0]
    assert len(turns) == agent.HISTORY and turns[-1]["content"] == "line 19"
    for part in (agent.TASKS["empathise"], "slower, let them finish", "angry", "Be brief.", "16,800"):
        assert part in system["content"]


@pytest.mark.parametrize("move", [m for m in agent.FIXED if f"{m}_en" in LINES])
def test_fixed_lines_are_never_written_by_the_model(move):
    model = Writes("Something else.")
    assert agent.word(model, f"{move}_en", "en", "calm", "continue", [])[1] == "fixed line" and not model.sent


@pytest.mark.parametrize("model", [None, Broken(), Writes("Pay today or go to court.")],
                         ids=["no model", "no internet", "unsafe"])
def test_the_fixed_line_stands_in(model):
    said, how = agent.word(model, "ask_date_en", "en", "calm", "continue", [])
    line = LINES["ask_date_en"]["text"].replace("{amount}", "five thousand")
    line = line.replace("{date}", closing.asked_by(date.today(), "en"))
    assert said == line and how.startswith("fixed line")


# ---- Sarvam Ava's turn: api/ava.py ----

def talking(borrower=None, lang="en"):
    voice = Voice()
    ava = Ava(voice)
    talk = Talk(lang, borrower, bool(borrower and borrower.vulnerable))
    move = "gentle" if talk.vulnerable else "open"
    talk.said("open" if move == "open" else "empathise", ava.fixed(talk, move))
    return ava, talk, voice


def turn(ava, talk, voice, text, label, state="calm", action="continue", allowed=()):
    voice.label = label
    move, day, why, agreed = ava.choose(talk, text, state, action, allowed)
    if move != "handoff":
        talk.said(move, ava.words(talk, move, state, action, "", day)[0], day)
    return move


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(st.sampled_from(agent.LABELS), states, st.sampled_from(ACTIONS)), max_size=8))
def test_a_vulnerable_borrower_only_ever_hears_gentle_lines(turns):
    ava, talk, voice = talking(SURESH)
    assert talk.latest is None
    for label, state, action in turns:
        move = turn(ava, talk, voice, "words", label, state, action)
        assert move == "handoff" or move in GENTLE
        if move == "handoff":
            break
    assert talk.agreed_date is None


@pytest.mark.parametrize("who, days_", [(PRIYA, 10), (RAHUL, 5), (None, 10)], ids=["priya", "rahul", "none"])
def test_the_latest_date_comes_from_the_profile(who, days_):
    assert Talk("en", who, False).latest == date.today() + timedelta(days=days_)


def test_asking_for_a_person_hands_over_and_says_why():
    ava, talk, voice = talking()
    assert turn(ava, talk, voice, "a manager please", "person") == "handoff"
    assert "person" in talk.lock and talk.flow["handoff"]


def test_refusing_the_latest_date_hands_over():
    ava, talk, voice = talking()
    assert turn(ava, talk, voice, "give me time", "later") == "lastdate"
    assert turn(ava, talk, voice, "no", "no") == "handoff" and talk.lock == "refused the latest date"


def test_going_round_ends_in_one_last_question_and_then_goodbye():
    ava, talk, voice = talking()
    moves = [turn(ava, talk, voice, "nice weather", "off_topic") for _ in range(STUCK_LIMIT + 1)]
    assert moves[-2:] == ["final", "bye"] and talk.outcome == "not agreed" and talk.lock is None


def test_going_round_with_an_upset_voice_just_says_goodbye():
    ava, talk, voice = talking()
    moves = [turn(ava, talk, voice, "nice weather", "off_topic", "angry") for _ in range(STUCK_LIMIT)]
    assert moves[-1] == "bye" and "final" not in moves


def test_the_same_question_again_after_an_answer_is_a_dodge():
    ava, talk, voice = talking()
    turn(ava, talk, voice, "how much?", "question_amount")
    assert talk.dodges == [] and talk.answered() == ["the amount"]
    turn(ava, talk, voice, "how much?", "question_amount")
    assert talk.dodges == ["asked the amount again, after Ava had answered"] and talk.evading() is None


def test_three_dodges_raise_the_flag_and_an_answer_clears_it():
    talk = Talk("en", None, False)
    talk.question = "When can you pay?"
    for _ in range(agent.UNANSWERED_FLAG):
        talk.judged("off_topic")
    assert talk.evading()["question"] == "When can you pay?"
    talk.judged("yes")
    assert talk.evading() is None


@pytest.mark.parametrize("move, kind", [("confirm", "promise"), ("callback", "call_back"), ("bye", "no_outcome"),
                                        ("noanswer", "no_outcome"), ("empathise", None)])
def test_the_ticket_each_ending_leaves(move, kind):
    offer = ticket_for(move, LATEST, "words")
    assert (offer and offer.kind) == kind
    if move == "confirm":
        assert offer.close_by == datetime(2026, 12, 24, 23, 59)


def test_no_voice_service_does_not_end_the_call():
    class Down:
        name = "Sarvam"

        def speech(self, *a, **k):
            raise ConnectionError

        def text(self, clip, lang):
            raise ConnectionError

    ava = Ava(Down())
    assert ava.audio("hello", "en") is None and ava.hear(b"", "en") == ""


@pytest.mark.parametrize("lang", ["en", "hi"])
@pytest.mark.parametrize("name", ["open", "ask_date", "empathise", "restructure", "handoff", "push", "thank", "repeat",
                                  "readback", "final", "bye", "callback", "confirm", "lastdate", "refused",
                                  "checkin", "noanswer", "gentle", "warn"])
def test_every_line_has_words_in_both_languages(lang, name):
    words = Ava(Voice()).fixed(Talk(lang, RAHUL, False), name, LATEST)
    assert words and "{" not in words


# ---- the last check before she speaks: api/app.py ----

@pytest.mark.parametrize("tone, allowed, spoken", [
    (PERSISTENT, [PUSH], True), (PERSISTENT, [], False), (CALM, [PUSH], False),
])
def test_urgency_needs_the_push_tone_and_the_latch(tone, allowed, spoken):
    assert (checked("Can you pay today?", tone, allowed) == "Can you pay today?") == spoken


@pytest.mark.parametrize("move, allowed, heard, gone", [
    ("push", [], False, True), ("push", [PUSH], False, False), ("lastdate", [], True, True),
    ("final", [], True, True), ("lastdate", [], False, False), ("empathise", [], True, False),
    ("warn", [], False, True), ("warn", ["warn about consequences"], False, False),
])
def test_a_line_the_latch_has_since_withdrawn(move, allowed, heard, gone):
    session = type("S", (), {})()
    session.allowed = allowed
    session.call = type("C", (), {})()
    session.call.guard = type("G", (), {"distress_heard": heard, "no_pressure": heard})()
    assert withdrawn(move, session) == gone
