"""The decision matrix beyond its rows (test_matrix.py): precedence, the edges of the talk-over rule, and what holds
for any call whatever happens in it."""
from dataclasses import asdict

import pytest
from hypothesis import given, settings, strategies as st

from lucent import matrix, profiles
from lucent.latch import ESCALATION, MIN_CONFIDENCE, Action
from lucent.matrix import (ANGRY, CHECK_IN, EASED, INPUTS, LET_FINISH, OFFER, PERSISTENT, PUSH, RESIGNED, SKIPPED, SLOW,
                           TALK_OVER_S, TALK_OVERS, TONES, Matrix, rows, run, shaped)
from lucent.policy import COOL_DOWN_S, TENSE_STEP_S
from lucent.profiles import BORROWERS

NAMES = [*INPUTS, *SKIPPED]
WHO = [None, *BORROWERS]


@pytest.fixture(params=[False, True], ids=["hni off", "hni on"])
def hni(request, monkeypatch):
    monkeypatch.setattr("lucent.profiles.HNI_ON", request.param)
    return request.param


def play(m, name):
    return m.skip(SKIPPED[name]) if name in SKIPPED else m.hear(INPUTS[name], PUSH)[0]


def after(*names, m=None):
    m = m or Matrix()
    for name in names:
        decision = play(m, name)
    return m, decision


def talk_twice(m, at=(1, 2)):
    for t in at:
        m.talked_over(t)
    return m


# ---- what holds for any call ----

calls = st.lists(st.tuples(st.sampled_from(NAMES), st.booleans()), max_size=90)


@settings(max_examples=200, deadline=None)
@given(calls, st.sampled_from(WHO), st.booleans())
def test_any_call_keeps_the_promises(seconds, who, hni_on):
    before, profiles.HNI_ON = profiles.HNI_ON, hni_on
    try:
        m, locked, heard_distress = Matrix(who), None, False
        for t, (name, talked) in enumerate(seconds):
            if talked:
                m.talked_over(t)
            d = play(m, name)
            heard_distress |= name == "distressed"
            assert d.action in d.allowed or d.action is Action.CONTINUE
            if locked:
                assert d.latched and d.reason == locked
            if d.latched:
                locked = d.reason
                assert (d.action, d.allowed, m.tone, m.spoken) == (Action.HAND_OFF, {Action.HAND_OFF}, None, None)
                continue
            assert m.tone in TONES
            if heard_distress or (who and who.vulnerable):
                assert not d.allowed & ESCALATION and m.tone is not PERSISTENT
            if m.easing:
                assert not d.allowed & ESCALATION and m.tone is not PERSISTENT
    finally:
        profiles.HNI_ON = before


@settings(max_examples=300, deadline=None)
@given(calls, st.sampled_from(WHO))
def test_talking_over_never_allows_more_or_locks_for_any_borrower(seconds, who):
    plain, cut = Matrix(who), Matrix(who)
    for t, (name, talked) in enumerate(seconds):
        if talked:
            cut.talked_over(t)
        a, b = play(plain, name), play(cut, name)
        assert b.allowed <= a.allowed and b.latched == a.latched
        assert b.action is not PUSH or a.action is PUSH


@settings(max_examples=300, deadline=None)
@given(calls, st.sampled_from(WHO))
def test_talking_over_never_makes_ava_faster(seconds, who):
    plain, cut = Matrix(who), Matrix(who)
    for t, (name, talked) in enumerate(seconds):
        if talked:
            cut.talked_over(t)
            assert not cut.spoken or cut.spoken.speed <= plain.spoken.speed      # before the next second too
        play(plain, name), play(cut, name)
        assert not cut.spoken or cut.spoken.speed <= plain.spoken.speed


def test_a_resigned_tone_stays_through_talk_overs_and_the_calm_after():
    m, _ = after(*["resigned"] * 3)
    talk_twice(m)
    assert m.tone is RESIGNED and m.easing
    after("calm", m=m)
    assert m.tone is RESIGNED


# ---- the edges of the talk-over rule ----

@pytest.mark.parametrize("apart, eases", [(0, True), (TALK_OVER_S - 1, True), (TALK_OVER_S, False), (600, False)])
def test_two_talk_overs_count_together_only_inside_the_window(apart, eases):
    assert talk_twice(Matrix(), at=(5, 5 + apart)).easing == eases


def test_each_talk_over_is_counted_however_far_apart():
    m = Matrix()
    assert [m.talked_over(t) for t in (0, 200, 400)] == [1, 2, 3] and not m.easing


def test_an_old_talk_over_does_not_stop_two_new_ones_counting():
    m = Matrix()
    m.talked_over(0)
    m.talked_over(500)
    assert not m.easing
    m.talked_over(501)
    assert m.easing


def test_a_third_talk_over_starts_the_calm_seconds_again():
    m = talk_twice(Matrix())
    after(*["calm"] * 30, m=m)
    assert m.ease_s == COOL_DOWN_S - 30
    m.talked_over(3)
    assert m.ease_s == COOL_DOWN_S


@pytest.mark.parametrize("name", ["angry", "stressed", "resigned", "unsure", "poor audio", "no answer"])
def test_only_calm_speaking_seconds_count_down(name):
    m = talk_twice(Matrix())
    after(name, m=m)
    assert m.ease_s == COOL_DOWN_S


def test_a_barely_confident_calm_second_counts_down():
    m = talk_twice(Matrix())
    m.hear({"state": "calm", "confidence": MIN_CONFIDENCE}, PUSH)
    assert m.ease_s == COOL_DOWN_S - 1


def test_a_locked_call_does_not_start_easing():
    m, d = after("distressed", "distressed", "distressed")
    assert d.latched
    talk_twice(m)
    assert not m.easing and m.tone is None and play(m, "calm").latched


def test_a_person_can_still_be_asked_for_while_easing():
    m = talk_twice(Matrix())
    d = m.hand_off()
    assert d.latched and m.tone is None and d.reason == "handed off on request"


def test_crying_still_locks_while_easing():
    m = talk_twice(Matrix())
    d, _ = m.hear({**INPUTS["calm"], "red_flag": "crying"}, PUSH)
    assert d.latched and m.tone is None


def test_three_distressed_seconds_still_lock_while_easing():
    m = talk_twice(Matrix())
    assert after("distressed", "distressed", "distressed", m=m)[1].latched


def test_the_record_says_why_there_is_no_pressure():
    m, _ = after(*["calm"] * 6)
    talk_twice(m)
    d = play(m, "calm")
    assert d.reason.endswith("; talked over: no pressure") and d.action is SLOW


@pytest.mark.parametrize("names, tone", [
    (["angry"] * TENSE_STEP_S, OFFER), (["resigned"] * 3, RESIGNED), (["no answer"], CHECK_IN),
], ids=["offer", "resigned", "check in"])
def test_a_stronger_tone_from_the_voice_wins_over_let_finish(names, tone):
    m = talk_twice(Matrix())
    after(*names, m=m)
    assert m.tone is tone and tone not in EASED


@pytest.mark.parametrize("names", [["calm"], ["calm"] * 6, ["angry"] * 3, ["stressed"] * 3, ["unsure"],
                                   ["angry"] * 3 + ["calm"] * 10, ["poor audio"]],
                         ids=["calm", "persistent", "angry", "stressed", "unsure", "cooling", "poor audio"])
def test_every_softer_tone_becomes_let_finish_while_easing(names):
    m = talk_twice(Matrix())
    d = after(*names, m=m)[1]
    assert m.tone is LET_FINISH and PUSH not in d.allowed
    assert m.spoken.speed == LET_FINISH.speed and "do not ask for money" in m.spoken.tone


def test_easing_keeps_an_action_that_is_already_stronger():
    m = talk_twice(Matrix())
    assert after(*["angry"] * TENSE_STEP_S, m=m)[1].action is Action.OFFER_RESTRUCTURING


@pytest.mark.parametrize("who", BORROWERS, ids=lambda b: b.borrower_id)
def test_let_finish_is_spoken_to_each_borrower_in_their_way(who):
    m = talk_twice(Matrix(who))
    assert m.spoken == shaped(LET_FINISH, m.traits) and "do not ask for money" in m.spoken.tone
    assert m.spoken.speed == (0.75 if who.age >= 60 else 0.85) or m.spoken.speed == round(0.85 * 0.85, 2)


# ---- locking, whoever the borrower is ----

@pytest.mark.parametrize("who", WHO, ids=lambda b: b.borrower_id if b else "none")
@pytest.mark.parametrize("names", [["distressed"] * 3, ["unsure"] * 3, ["poor audio"] * 10],
                         ids=["distressed", "unsure", "poor audio"])
def test_the_latch_rows_lock_for_every_profile(who, names, hni):
    assert after(*names, m=Matrix(who))[1].latched


@pytest.mark.parametrize("who", BORROWERS, ids=lambda b: b.borrower_id)
def test_a_profile_never_pushes_before_a_plain_call_would(who, hni):
    plain, theirs = run(["calm"] * 8), run(["calm"] * 8, who)
    for a, b in zip(plain, theirs):
        assert b["action"] != PUSH.value or a["action"] == PUSH.value


# ---- what the Matrix screen is told ----

def test_the_screen_lists_every_tone_and_the_talk_over_rule():
    shown = {t["id"]: t for t in rows(crying=False)["tones"]}
    assert set(shown) == {t.id for t in TONES} | {"hold"}
    assert all(shown[t.id] == asdict(t) for t in TONES)
    assert shown["let_finish"]["voice"] == f"Talked over Ava {TALK_OVERS} times in {TALK_OVER_S} s"
    assert ANGRY in TONES and len({t.id for t in TONES}) == len(TONES)


def test_the_screen_runs_every_input_it_offers():
    offered = rows(crying=True)["inputs"]
    out = run(offered)
    assert [s["input"] for s in out] == offered
    assert all(s["latched"] == (s["tone"] is None) for s in out)


@pytest.mark.parametrize("profile", WHO)
def test_no_tone_is_ever_spoken_faster_than_normal(profile):
    assert all(shaped(tone, profiles.traits(profile) if profile else []).speed <= 1.0 for tone in TONES)
