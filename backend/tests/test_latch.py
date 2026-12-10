"""Tests for the safety latch (lucent/latch.py).

Two kinds:
- Plain examples: one known call each, easy to read.
- Property tests (Hypothesis): thousands of random and broken calls; the rules must hold for all.
Run: python -m pytest tests -q
"""

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from lucent.latch import ESCALATION, RED_FLAGS, STATES, Action, CallGuard

PUSH = Action.PUSH_PAYMENT_TODAY
calm = {"state": "calm", "confidence": 0.9}


def run(readings, requested=PUSH):
    g = CallGuard()
    return g, [g.step(r, requested) for r in readings]


# ---------------- plain examples ----------------

def test_calm_call_allows_escalation_after_three_calm_windows():
    _, d = run([calm] * 4)
    assert [x.action for x in d] == [Action.CONTINUE, Action.CONTINUE, PUSH, PUSH]


def test_two_of_three_distressed_closes_latch():
    g, d = run([calm, {"state": "distressed", "confidence": 0.8}, calm,
                {"state": "distressed", "confidence": 0.8}])
    assert not d[1].latched and d[3].latched and d[3].action is Action.HAND_OFF


def test_resigned_latches_like_distress():
    g, _ = run([{"state": "resigned", "confidence": 0.8}] * 2)
    assert g.latched


def test_red_flag_closes_at_once():
    g, d = run([calm, {"state": "calm", "confidence": 0.9, "red_flag": "crying"}])
    assert d[1].latched and "crying" in d[1].reason


def test_calm_after_distress_stays_latched():
    _, d = run([{"state": "distressed", "confidence": 0.9}] * 2 + [calm] * 50)
    assert all(x.action is Action.HAND_OFF for x in d[1:])


def test_angry_blocks_escalation_but_does_not_latch():
    g, d = run([calm, calm, calm, {"state": "angry", "confidence": 0.9}])
    assert d[3].action is Action.SLOW_DOWN_EMPATHISE and not g.latched
    assert not (d[3].allowed & ESCALATION)


def test_angry_ends_calm_run():
    # After anger, escalation needs 3 fresh calm windows.
    _, d = run([calm] * 3 + [{"state": "angry", "confidence": 0.9}] + [calm] * 3)
    assert [x.action for x in d[4:]] == [Action.CONTINUE, Action.CONTINUE, PUSH]


def test_two_missing_readings_hand_off():
    g, _ = run([calm, None, None])
    assert g.latched


def test_low_confidence_calm_does_not_allow_escalation():
    _, d = run([{"state": "calm", "confidence": 0.6}] * 5)
    assert all(x.action is Action.CONTINUE for x in d)


def test_latch_cannot_be_opened_from_outside():
    g, _ = run([{"state": "distressed", "confidence": 0.9}] * 2)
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


def is_bad(r):
    from lucent.latch import _clean
    w = _clean(r)
    return w.state in ("distressed", "resigned") or w.state is None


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
def test_escalation_only_after_three_confident_calm_windows(steps):
    g = CallGuard()
    from lucent.latch import _clean
    hist = []
    for r, req in steps:
        w = _clean(r)
        hist.append(w.state == "calm" and w.confidence >= 0.7 and not w.red_flag)
        d = g.step(r, req)
        if d.action in ESCALATION or d.allowed & ESCALATION:
            assert len(hist) >= 3 and all(hist[-3:]) and not d.latched


@SETTINGS
@given(call)
def test_red_flag_or_two_bad_of_three_always_latches(steps):
    from lucent.latch import _clean
    g = CallGuard()
    recent = []
    for r, req in steps:
        w = _clean(r)
        recent = (recent + [is_bad(r)])[-3:]
        d = g.step(r, req)
        if w.red_flag or sum(recent) >= 2:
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
