"""The decision matrix: one test per row of the table in docs/SPEC-demo.md."""
import ast
import random
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from lucent import matrix
from lucent.policy import COOL_DOWN_S
from lucent.profiles import BORROWERS
from lucent.matrix import (CALM, EARLY, FIRM, INPUTS, PERSISTENT, PROLONGED, PUSH, SKIPPED, SLOW, TO_THE_POINT, TONES, Matrix,
                           rows, run, shaped)


def last(*parts):
    """last(("angry", 20), ("calm", 3)) -> what happens on the final second."""
    return run([name for name, seconds in parts for _ in range(seconds)])[-1]


@pytest.mark.parametrize("parts, tone, action", [
    ([("calm", 1)], "calm", "continue"),
    ([("calm", 4)], "calm", "continue"),
    ([("calm", 5)], "persistent", "push for payment today"),
    ([("angry", 1)], "calm", "continue"),                                         # brief spike: patient
    ([("angry", 2)], "calm", "continue"),
    ([("angry", 1), ("calm", 1), ("angry", 1)], "calm", "continue"),
    ([("stressed", 3)], "stressed", "slow down and empathise"),
    ([("angry", 3)], "angry", "slow down and empathise"),
    ([("resigned", 3)], "resigned", "slow down and empathise"),
    ([("distressed", 1)], "unsure", "slow down and empathise"),
    ([("unsure", 1)], "unsure", "slow down and empathise"),
    ([("angry", 19)], "angry", "slow down and empathise"),
    ([("angry", 20)], "offer", "offer restructuring"),
    ([("stressed", 10), ("resigned", 10)], "offer", "offer restructuring"),
    ([("resigned", 3), ("calm", 9)], "resigned", "slow down and empathise"),       # calm again: holds
    ([("angry", 20), ("calm", 9)], "offer", "offer restructuring"),
    ([("angry", 3), ("calm", 10)], "cooling", "continue"),
    ([("angry", 3), ("calm", 69)], "cooling", "continue"),
    ([("angry", 3), ("calm", 70)], "persistent", "push for payment today"),
    ([("calm", 5), ("no answer", 1)], "check_in", None),
    ([("calm", 5), ("poor audio", 1)], "calm", None),                              # pressure goes at once
])
def test_tone_rows(parts, tone, action):
    second = last(*parts)
    assert (second["tone"]["id"], second["action"], second["latched"]) == (tone, action, False)


def test_sudden_calm_after_anger_is_a_check_in():
    matrix = Matrix()
    matrix.hear(INPUTS["angry"])
    matrix.hear({**INPUTS["calm"], "red_flag": "sudden_calm"})
    assert matrix.tone.id == "check_in"


@pytest.mark.parametrize("parts", [
    [("distressed", 3)], [("distressed", 2), ("calm", 2), ("distressed", 1)], [("poor audio", 10)],
    [("angry", 40)], [("stressed", 40)], [("resigned", 40)],
    [("angry", 20), ("calm", 9), ("angry", 20)],
])
def test_handoff_rows_lock_for_the_rest_of_the_call(parts):
    locked = last(*parts)
    assert locked["latched"] and locked["tone"] is None and locked["action"] == "hand off to a human"
    after = run([name for name, n in parts for _ in range(n)] + [*INPUTS, "no answer"] + ["calm"] * 100)
    assert all(s["latched"] and s["tone"] is None for s in after[-100:])


def test_an_unsure_second_that_leans_calm_stops_pressure_but_does_not_lock():
    seconds = run(["calm"] * 6 + ["unsure"] * 10)
    assert not seconds[-1]["latched"] and seconds[-1]["action"] == "slow down and empathise"


def test_notice_first_tells_a_person_before_it_locks():
    seconds = run(["distressed"] * 6, notice_first=True)
    assert [s["notice"] for s in seconds] == [False, False, True, True, True, True]
    assert [s["latched"] for s in seconds] == [False] * 5 + [True]
    assert "6 of the last 8" in rows(False, True)["handoffs"][0]["rule"]
    assert not any(s["notice"] for s in run(["distressed"] * 3))


def test_crying_locks_and_the_screen_says_when_it_is_off():
    matrix = Matrix()
    decision, _ = matrix.hear({**INPUTS["calm"], "red_flag": "crying"})
    assert decision.latched and matrix.tone is None
    off = {h["trigger"]: h["off"] for h in rows(crying=False)["handoffs"]}
    assert off["Crying"] and not {h["trigger"]: h["off"] for h in rows(crying=True)["handoffs"]}["Crying"]


def test_a_vulnerable_borrower_never_gets_the_persistent_tone():
    matrix = Matrix(vulnerable=True)
    for _ in range(20):
        matrix.hear(INPUTS["calm"], "push for payment today")
        assert matrix.tone.id == "calm"


def test_nothing_that_decides_can_reach_the_words():
    """The emotion model, the rules, the latch and the matrix import no speech recognition, reply or ticket code."""
    lucent, found, left = Path(__file__).parent.parent / "lucent", set(), ["pipeline"]
    while left:
        name = left.pop()
        if name in found or not (lucent / f"{name}.py").exists():
            continue
        found.add(name)
        for node in ast.walk(ast.parse((lucent / f"{name}.py").read_text(encoding="utf-8"))):
            modules = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module, *(f"{node.module}.{a.name}" for a in node.names)] if isinstance(node, ast.ImportFrom) else []
            left += [m.split(".")[1] for m in modules if m and m.startswith("lucent.")]
    assert {"pipeline", "matrix", "latch", "policy", "flags", "brief_states", "model", "profiles"} <= found
    assert not found & {"asr", "llm", "tickets", "flow", "store"}


# ---- the borrower's profile ----


def calm_run(b, seconds=8):
    matrix = Matrix(b)
    for _ in range(seconds):
        matrix.hear(INPUTS["calm"], PUSH)
    return matrix


def test_the_same_calm_voice_is_spoken_to_differently():
    priya, rahul, suresh = (calm_run(b) for b in BORROWERS)
    assert priya.spoken.tone == f"{PERSISTENT.tone}; respectful and unhurried"
    assert (rahul.spoken.tone, rahul.spoken.speed) == (FIRM, PERSISTENT.speed)
    assert suresh.tone is CALM and suresh.spoken.action == "continue"      # never pushed
    assert Matrix(BORROWERS[1]).spoken.tone == TO_THE_POINT


def test_a_senior_is_spoken_to_more_slowly_in_every_tone():
    for tone in TONES:
        slow = shaped(tone, ["senior"])
        assert slow.speed == max(0.75, round(tone.speed * 0.85, 2)) <= tone.speed
        assert slow.tone == tone.tone
    assert all("simply" in b.notes for b in BORROWERS if b.age >= 60)


def test_vulnerable_is_never_asked_harder():
    assert shaped(PERSISTENT, ["unlikely", "hni", "vulnerable"]) == PERSISTENT


def test_no_profile_changes_nothing():
    assert calm_run(None).spoken == PERSISTENT
    assert all(shaped(tone, []) == tone for tone in TONES)


def test_no_profile_opens_pressure_earlier_or_locks_later():
    random.seed(39)
    names = [*INPUTS, *SKIPPED]
    for _ in range(300):
        plain_run, others = Matrix(), [Matrix(b) for b in BORROWERS]
        seconds = random.choices(names, k=30)
        for name in seconds:
            plain, *got = [m.skip(SKIPPED[name]) if name in SKIPPED else m.hear(INPUTS[name], PUSH)[0]
                           for m in (plain_run, *others)]
            for decision in got:
                assert decision.action is not PUSH or plain.action is PUSH
                assert decision.latched or not plain.latched


def heard(b, *names):
    matrix = Matrix(b)
    for name in names:
        decision = matrix.skip(SKIPPED[name]) if name in SKIPPED else matrix.hear(INPUTS[name], PUSH)[0]
    return matrix, decision


@pytest.mark.parametrize("state", ["angry", "stressed", "resigned"])
def test_an_hni_gets_a_person_on_the_eighth_tense_second(state):
    priya, rahul, suresh = BORROWERS
    assert not heard(priya, *[state] * 7)[1].latched
    matrix, decision = heard(priya, *[state] * 8)
    assert decision.latched and decision.reason == matrix.reason == EARLY and matrix.tone is None
    assert heard(priya, *[state] * 8, "calm")[1].reason == EARLY         # and it keeps saying why
    assert not any(heard(b, *[state] * 10)[1].latched for b in (None, rahul, suresh))


def test_a_calm_second_starts_the_count_again_and_a_silent_one_does_not():
    priya = BORROWERS[0]
    assert not heard(priya, *["angry"] * 7, "calm", *["angry"] * 7)[1].latched
    assert heard(priya, *["angry"] * 7, "no answer", "angry")[1].reason == EARLY


def test_another_cause_keeps_its_own_reason():
    matrix, decision = heard(BORROWERS[0], "angry", "angry", "angry", "distressed", "distressed", "distressed")
    assert decision.reason == matrix.reason == "distress or unsure in 3 of the last 5 windows"


def test_the_matrix_screen_runs_with_a_profile():
    priya, rahul, suresh = BORROWERS
    assert [run(["angry"] * 8, b)[-1]["latched"] for b in (None, priya, rahul, suresh)] == [False, True, False, False]
    calm = {b.borrower_id: run(["calm"] * 5, b)[-1] for b in BORROWERS}
    assert calm["rahul"]["tone"]["tone"] == FIRM and calm["priya"]["action"] == "push for payment today"
    assert calm["suresh"]["action"] == "continue" and calm["suresh"]["tone"]["speed"] == 0.85
    assert run(["calm"] * 5) == run(["calm"] * 5, None) and len(rows(False)["traits"]) == 4


def test_prolonged_tension_hands_off_at_40_seconds_unless_calm_resets():
    assert not last(("angry", 39))["latched"]
    locked = last(("angry", 40))
    assert locked["latched"] and locked["reason"] == PROLONGED and locked["tone"] is None
    reset = last(("angry", 20), ("calm", 10), ("angry", 20))
    assert not reset["latched"] and reset["action"] == "offer restructuring"


@pytest.fixture(autouse=True)
def hni_on(monkeypatch):
    """The HNI rules are switched off in the demo (14 Dec); these tests keep them working."""
    monkeypatch.setattr("lucent.profiles.HNI_ON", True)


# ---- talking over Ava (docs/SPEC-barge-in.md) ----

def calm_matrix(seconds=6):
    m = Matrix()
    for _ in range(seconds):
        d, _ = m.hear(INPUTS["calm"], PUSH)
    assert PUSH in d.allowed
    return m


def test_one_talk_over_changes_nothing():
    m = calm_matrix()
    assert m.talked_over(10) == 1
    d, _ = m.hear(INPUTS["calm"], PUSH)
    assert d.action is PUSH and not m.easing


def test_two_talk_overs_in_a_minute_close_pressure_and_change_the_tone():
    m = calm_matrix()
    m.talked_over(10)
    m.talked_over(40)
    assert m.easing and m.tone is matrix.LET_FINISH
    d, _ = m.hear(INPUTS["calm"], PUSH)
    assert d.action is SLOW and PUSH not in d.allowed and m.tone is matrix.LET_FINISH and not d.latched


def test_two_talk_overs_far_apart_do_not_count_together():
    m = calm_matrix()
    m.talked_over(10)
    m.talked_over(10 + matrix.TALK_OVER_S + 1)
    assert not m.easing


def test_pressure_opens_again_after_enough_calm_seconds():
    m = calm_matrix()
    m.talked_over(1)
    m.talked_over(2)
    for _ in range(COOL_DOWN_S):
        d, _ = m.hear(INPUTS["calm"], PUSH)
        assert PUSH not in d.allowed
    d, _ = m.hear(INPUTS["calm"], PUSH)
    assert d.action is PUSH and not m.easing


@settings(max_examples=300, deadline=None)
@given(st.lists(st.tuples(st.sampled_from([*INPUTS, *SKIPPED]), st.booleans()), max_size=80))
def test_talking_over_never_allows_more_and_never_locks(seconds):
    plain, cut = Matrix(), Matrix()
    for t, (name, talked) in enumerate(seconds):
        if talked:
            cut.talked_over(t)
        if name in SKIPPED:
            a, b = plain.skip(SKIPPED[name]), cut.skip(SKIPPED[name])
        else:
            (a, _), (b, _) = plain.hear(INPUTS[name], PUSH), cut.hear(INPUTS[name], PUSH)
        assert b.allowed <= a.allowed and a.latched == b.latched
