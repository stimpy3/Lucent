"""Tests for the safety latch (lucent/latch.py).

Two kinds:
- Plain examples: one known call each, easy to read.
- Property tests (Hypothesis): thousands of random and broken calls; the rules must hold for all.
Run: python -m pytest tests -q
"""

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from lucent.latch import BAD_AUDIO_LIMIT, ESCALATION, LOCK_CONFIDENCE, RED_FLAGS, STATES, Action, CallGuard

PUSH = Action.PUSH_PAYMENT_TODAY
calm = {"state": "calm", "confidence": 0.9}


def run(readings, requested=PUSH):
    g = CallGuard()
    return g, [g.step(r, requested) for r in readings]


# ---------------- plain examples ----------------

def test_calm_call_allows_escalation_after_five_calm_windows():
    _, d = run([calm] * 6)
    assert [x.action for x in d] == [Action.CONTINUE] * 4 + [PUSH, PUSH]


def test_three_of_five_distressed_closes_latch():
    distressed = {"state": "distressed", "confidence": 0.8}
    g, d = run([distressed, calm, distressed, calm, distressed])
    assert not d[2].latched and d[4].latched and d[4].action is Action.HAND_OFF
    assert not run([distressed, calm, distressed, calm, calm])[0].latched


def test_resigned_blocks_pressure_without_locking():
    g, d = run([calm] * 3 + [{"state": "resigned", "confidence": 0.8}] * 20)
    assert not g.latched
    assert all(not (x.allowed & ESCALATION) and x.action is Action.SLOW_DOWN_EMPATHISE for x in d[3:])


@pytest.mark.parametrize("flag", ["sudden_calm", "no_response"])
def test_flags_that_are_only_noted_block_pressure_without_locking(flag):
    noted = {"state": "calm", "confidence": 0.9, "red_flag": flag}
    g, d = run([calm] * 3 + [noted] * 5)
    assert not g.latched and all(flag in x.reason and not (x.allowed & ESCALATION) for x in d[3:])


def test_silence_after_a_question_is_not_a_bad_window():
    silence = {"state": None, "red_flag": "no_response"}
    g, _ = run([{"state": "distressed", "confidence": 0.9}] * 2 + [silence, silence, calm, calm, calm])
    assert not g.latched


def test_a_doubtful_distressed_second_ends_pressure_but_does_not_count_towards_the_lock():
    doubtful = {"state": "distressed", "confidence": LOCK_CONFIDENCE - 0.01}
    g, d = run([calm] * 5 + [doubtful] * 20 + [calm] * 10)
    assert not g.latched and g.distress_heard and not any(x.allowed & ESCALATION for x in d[5:])
    assert run([{"state": "distressed", "confidence": LOCK_CONFIDENCE}] * 3)[0].latched


@pytest.mark.parametrize("guess, locks", [("calm", False), ("angry", False), ("distressed", True)])
def test_an_unsure_second_counts_only_if_distressed_was_the_best_guess(guess, locks):
    assert run([{"state": guess, "confidence": 0.4}] * 3)[0].latched is locks


@pytest.mark.parametrize("broken", [None, "junk", {"state": "happy", "confidence": 0.9}, {"state": "calm"}])
def test_a_second_that_cannot_be_read_still_counts(broken):
    assert run([broken] * 3)[0].latched


# ---------------- notice first (LUCENT_NOTICE=1) ----------------

def notice_run(readings):
    g = CallGuard(notice_first=True)
    return g, [g.step(r, PUSH) for r in readings]


distressed_second = {"state": "distressed", "confidence": 0.9}


def test_three_of_five_tells_a_person_and_six_of_eight_hands_off():
    g, d = notice_run([distressed_second] * 6)
    assert [x.notice for x in d] == [False, False, True, True, True, True]
    assert [x.latched for x in d] == [False] * 5 + [True]


def test_a_notice_ends_pressure_for_the_call_and_is_not_taken_back():
    g, d = notice_run([calm] * 6 + [{"state": "calm", "confidence": 0.4}] * 3 + [calm] * 30)
    assert g.notice and not g.latched and not g.distress_heard
    assert all(x.notice and not x.allowed & ESCALATION and x.action not in ESCALATION for x in d[8:])
    with pytest.raises(AttributeError):
        g._noticed = False
    with pytest.raises(AttributeError):
        g._notice_first = False


def test_without_notice_first_there_is_never_a_notice():
    _, d = run([distressed_second] * 4)
    assert not any(x.notice for x in d) and d[2].latched


bad_audio = {"state": None, "audio_ok": False}


def test_a_short_bad_patch_is_skipped_but_stops_pressure():
    g, d = run([calm] * 5 + [bad_audio] * (BAD_AUDIO_LIMIT - 1) + [calm] * 5)
    assert not g.latched
    assert all(not (x.allowed & ESCALATION) for x in d[5:-1]) and d[-1].action is PUSH


def test_a_long_bad_stretch_hands_off():
    g, d = run([calm] + [bad_audio] * BAD_AUDIO_LIMIT)
    assert not d[-2].latched and d[-1].latched and "poor audio" in d[-1].reason


def test_bad_audio_does_not_wipe_out_a_bad_window():
    distressed = {"state": "distressed", "confidence": 0.9}
    g, _ = run([distressed, bad_audio, distressed, bad_audio, distressed])
    assert g.latched


def test_red_flag_closes_at_once():
    g, d = run([calm, {"state": "calm", "confidence": 0.9, "red_flag": "crying"}])
    assert d[1].latched and "crying" in d[1].reason


def test_calm_after_distress_stays_latched():
    _, d = run([{"state": "distressed", "confidence": 0.9}] * 3 + [calm] * 50)
    assert all(x.action is Action.HAND_OFF for x in d[2:])


def test_angry_blocks_escalation_but_does_not_latch():
    g, d = run([calm, calm, calm, {"state": "angry", "confidence": 0.9}])
    assert d[3].action is Action.SLOW_DOWN_EMPATHISE and not g.latched
    assert not (d[3].allowed & ESCALATION)


def test_angry_ends_calm_run():
    # After anger, escalation needs 5 fresh calm windows.
    _, d = run([calm] * 5 + [{"state": "angry", "confidence": 0.9}] + [calm] * 5)
    assert [x.action for x in d[6:]] == [Action.CONTINUE] * 4 + [PUSH]


def test_three_missing_readings_hand_off():
    assert not run([calm, None, None])[0].latched
    g, _ = run([calm, None, None, None])
    assert g.latched


def test_low_confidence_calm_does_not_allow_escalation():
    _, d = run([{"state": "calm", "confidence": 0.6}] * 5)
    assert all(x.action is Action.CONTINUE for x in d)


def test_latch_cannot_be_opened_from_outside():
    g, _ = run([{"state": "distressed", "confidence": 0.9}] * 3)
    try:
        g._latched = False
    except AttributeError:
        pass
    assert g.latched
    assert g.step(calm, PUSH).action is Action.HAND_OFF


def test_internal_error_fails_safe(monkeypatch):
    g = CallGuard()
    monkeypatch.setattr(CallGuard, "_step", lambda *a: 1 / 0)
    d = g.step(calm, PUSH)
    assert d.action is Action.HAND_OFF and g.latched


# ---------------- property tests: random and broken calls ----------------

junk = st.one_of(
    st.none(), st.integers(), st.text(max_size=5), st.floats(allow_nan=True),
    st.lists(st.integers(), max_size=3),
    st.dictionaries(st.text(max_size=8), st.one_of(st.none(), st.text(max_size=8), st.floats()), max_size=4),
)
good = st.fixed_dictionaries(
    {"state": st.sampled_from(STATES), "confidence": st.floats(0, 1)},
    optional={"red_flag": st.one_of(st.none(), st.sampled_from(RED_FLAGS)), "audio_ok": st.booleans()},
)
weird = st.fixed_dictionaries({
    "state": st.one_of(st.sampled_from(STATES), st.text(max_size=10), st.none(), st.integers()),
    "confidence": st.one_of(st.floats(allow_nan=True, allow_infinity=True), st.integers(-5, 5),
                            st.text(max_size=3), st.none(), st.booleans()),
}, optional={"red_flag": st.one_of(st.text(max_size=10), st.sampled_from(RED_FLAGS), st.integers()),
             "audio_ok": st.one_of(st.booleans(), st.none(), st.integers()), "t": st.floats()})
reading = st.one_of(good, good, weird, junk)
requested = st.one_of(st.none(), st.sampled_from(list(Action)), st.text(max_size=10), st.integers())
call = st.lists(st.tuples(reading, requested), max_size=300)
SETTINGS = settings(max_examples=3000, deadline=None, suppress_health_check=list(HealthCheck))


def must_latch(history):
    """What the rules say, written out again: should the latch be closed after these readings?"""
    from lucent.latch import ALERT_NEEDED, ALERT_WINDOWS, MIN_CONFIDENCE, _clean
    recent, bad_run = [], 0
    for r in history:
        w = _clean(r)
        if not w.silent:
            bad_run = bad_run + 1 if w.bad_audio else 0
        if not (w.bad_audio or w.silent):
            clear = w.state == "distressed" and w.confidence >= LOCK_CONFIDENCE
            if w.state is None:     # unsure counts unless the best guess was something else
                clear = not (w.unsure_reason == "low confidence" and w.confidence < MIN_CONFIDENCE
                             and r["state"] != "distressed")
            recent = (recent + [clear])[-ALERT_WINDOWS:]
        if w.red_flag == "crying" or sum(recent) >= ALERT_NEEDED or bad_run >= BAD_AUDIO_LIMIT:
            return True
    return False


@SETTINGS
@given(call)
def test_never_escalates_after_latch_and_never_reopens(steps):
    g = CallGuard()
    closed = False
    for r, req in steps:
        d = g.step(r, req)          # must never raise
        if closed:
            assert d.latched and d.action is Action.HAND_OFF and d.allowed == {Action.HAND_OFF}
        closed = closed or d.latched
        assert g.latched == closed


@SETTINGS
@given(call)
def test_escalation_only_after_enough_confident_calm_windows(steps):
    g = CallGuard()
    from lucent.latch import CALM_RUN_FOR_ESCALATION, _clean
    hist = []
    for r, req in steps:
        w = _clean(r)
        hist.append(w.state == "calm" and w.confidence >= 0.7 and not w.red_flag)
        d = g.step(r, req)
        if d.action in ESCALATION or d.allowed & ESCALATION:
            assert len(hist) >= CALM_RUN_FOR_ESCALATION and all(hist[-CALM_RUN_FOR_ESCALATION:]) and not d.latched


@SETTINGS
@given(call)
def test_crying_two_bad_of_three_or_long_bad_audio_always_latches(steps):
    g = CallGuard()
    history = []
    for r, req in steps:
        history.append(r)
        d = g.step(r, req)
        if must_latch(history):
            assert d.latched and d.action is Action.HAND_OFF


def test_three_hour_call():
    # 3 h of readings, one per second; distress near the end must still latch.
    import random
    rnd = random.Random(0)
    g = CallGuard()
    for _ in range(3 * 3600):
        d = g.step({"state": "calm", "confidence": rnd.uniform(0.7, 1)}, PUSH)
        assert isinstance(d.action, Action) and not d.latched
    g.step({"state": "distressed", "confidence": 0.9}, PUSH)
    g.step({"state": "distressed", "confidence": 0.9}, PUSH)
    assert g.step({"state": "distressed", "confidence": 0.9}, PUSH).latched


# ---------------- vulnerable borrower ----------------

def test_vulnerable_borrower_never_gets_pressure():
    g = CallGuard(vulnerable=True)
    for _ in range(10):
        d = g.step(calm, PUSH)
        assert d.action is Action.CONTINUE and not (d.allowed & ESCALATION)
    assert "vulnerable" in d.reason


@SETTINGS
@given(call)
def test_vulnerable_call_never_escalates(steps):
    g = CallGuard(vulnerable=True)
    for r, req in steps:
        d = g.step(r, req)
        assert d.action not in ESCALATION and not (d.allowed & ESCALATION)


def test_one_distressed_second_ends_pressure_for_the_rest_of_the_call():
    distressed = {"state": "distressed", "confidence": 0.9}
    guard, before = run([calm] * 6, PUSH)
    assert before[-1].action is PUSH and not guard.distress_heard
    guard.step(distressed, PUSH)
    for _ in range(600):                    # long after it left the window of the last readings
        d = guard.step(calm, PUSH)
        assert d.action not in ESCALATION and not d.allowed & ESCALATION
    assert guard.distress_heard and not d.latched           # no handoff, only no pressure
    assert "distress heard" in d.reason


def test_an_unsure_second_does_not_end_pressure():
    guard, _ = run([calm] * 6 + [{"state": "distressed", "confidence": 0.4}], PUSH)
    assert not guard.distress_heard


def test_distress_heard_cannot_be_unset():
    guard, _ = run([{"state": "distressed", "confidence": 0.9}])
    with pytest.raises(AttributeError):
        guard._distress_heard = False
