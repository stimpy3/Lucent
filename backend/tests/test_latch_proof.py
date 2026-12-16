"""Exhaustive check of the latch: every state CallGuard can reach, against every kind of input.

Random tests try some calls. This walks the whole state machine instead, so a
rule it checks holds for calls of any length.

Why a finite walk covers every call:
- Inputs: `_clean` turns anything into a Window, and `_step` reads only its state, red flag, poor-audio and
  silent marks, and whether confidence reaches ESCALATE_CONFIDENCE. The readings below cover each value of
  each, both sides of both thresholds, and junk. The request is nothing, each Action, or junk.
- States: latched, vulnerable, distress heard, the last ALERT_WINDOWS bad/good marks, and two counters. The poor-audio
  count stops at BAD_AUDIO_LIMIT because the latch closes there. The calm count grows without limit, but
  `_step` only asks whether it is zero or at least CALM_RUN_FOR_ESCALATION, so it is capped there.

It covers latch.py only, not the model that produces the readings.
"""
import itertools
import math

import pytest

from lucent import latch
from lucent.latch import (ALERT_WINDOWS, CALM_RUN_FOR_ESCALATION, ESCALATE_CONFIDENCE, ESCALATION, LOCK_CONFIDENCE,
                          MIN_CONFIDENCE, RED_FLAGS, STATES, Action, CallGuard, _clean)

HANDOFF_ONLY = frozenset({Action.HAND_OFF})


def readings():
    """One reading for each distinct Window."""
    confidences = (0.0, MIN_CONFIDENCE - 0.01, MIN_CONFIDENCE, ESCALATE_CONFIDENCE - 0.01, ESCALATE_CONFIDENCE, 1.0,
                   LOCK_CONFIDENCE - 0.01, LOCK_CONFIDENCE,
                   -1.0, 2.0, math.nan, True, "high", None)
    out = [None, 7, "junk", [], {}]
    for state, conf, audio_ok, flag in itertools.product((*STATES, None, "happy"), confidences,
                                                         (True, False, "maybe"), (*RED_FLAGS, None, "other")):
        out.append({"state": state, "confidence": conf, "audio_ok": audio_ok, "red_flag": flag})
    return list({_clean(r): r for r in out}.items())      # [(window, reading)]


def key(g):
    return (g._latched, g._vulnerable, tuple(g._recent), min(g._calm_run, CALM_RUN_FOR_ESCALATION), g._bad_audio_run,
            g._distress_heard, g._notice_first, g._noticed, tuple(g._heard))


def guard_in(state):
    latched, vulnerable, recent, calm_run, bad_audio_run, distress_heard, notice_first, noticed, heard = state
    g = CallGuard(vulnerable, notice_first)
    g._recent.extend(recent)
    g._heard.extend(heard)
    object.__setattr__(g, "_noticed", noticed)
    for name, value in (("_latched", latched), ("_calm_run", calm_run), ("_bad_audio_run", bad_audio_run),
                        ("_distress_heard", distress_heard)):
        object.__setattr__(g, name, value)
    return g


@pytest.mark.parametrize("notice_first", [False, True], ids=["plain", "notice_first"])
def test_no_reachable_state_and_no_input_breaks_a_promise(notice_first, monkeypatch):
    windows = ALERT_WINDOWS
    if notice_first:
        # Two windows of 5 and 8 give too many states to walk. The rules do not depend on the sizes, so walk
        # smaller ones: the lock still needs more than the notice does.
        windows = 6
        monkeypatch.setattr(latch, "NOTICE_LOCK_WINDOWS", windows)
        monkeypatch.setattr(latch, "NOTICE_LOCK_NEEDED", 4)
        monkeypatch.setattr(latch, "BAD_AUDIO_LIMIT", 2)
    inputs, requests = readings(), (None, *Action, "junk")
    if notice_first:        # two windows make far more states: one request of each kind is enough
        requests = (None, Action.PUSH_PAYMENT_TODAY, Action.HAND_OFF)
        # one reading for each thing the two windows and the rules can tell apart
        inputs = list({(w.state, w.confidence >= MIN_CONFIDENCE, w.confidence >= LOCK_CONFIDENCE,
                        w.confidence >= ESCALATE_CONFIDENCE, w.red_flag, w.bad_audio, w.silent, w.guess): (w, r)
                       for w, r in inputs}.values())
    todo = [key(CallGuard(False, notice_first)), key(CallGuard(True, notice_first))]
    seen, checked = set(todo), 0
    while todo:
        before = todo.pop()
        was_latched, vulnerable = before[0], before[1]
        for (window, reading), requested in itertools.product(inputs, requests):
            g = guard_in(before)
            d = g.step(reading, requested)
            checked += 1
            where = (before, window, requested, d)
            assert not d.reason.startswith("internal error"), where
            assert d.latched == g.latched and (g.latched or not was_latched), where      # it never reopens
            if d.latched:
                assert d.action is Action.HAND_OFF and d.allowed == HANDOFF_ONLY, where
            assert d.action in d.allowed or d.action in (Action.CONTINUE, Action.SLOW_DOWN_EMPATHISE), where
            # a call already latched is not read again, so it cannot newly hear distress
            assert g.distress_heard == (before[5] or (not was_latched and window.state == "distressed")), where
            assert d.notice == g.notice and (g.notice or not before[7]), where          # a notice stays
            assert notice_first or not g.notice, where
            if vulnerable or d.latched or g.distress_heard or g.notice:     # once heard, never again
                assert d.action not in ESCALATION and not d.allowed & ESCALATION, where
            if window.red_flag == "crying":
                assert d.latched, where
            if d.allowed & ESCALATION:          # only after enough calm, confident windows
                assert g._calm_run >= CALM_RUN_FOR_ESCALATION, where
            if not window.silent and (window.state != "calm" or window.red_flag):
                assert not d.allowed & ESCALATION and d.action not in ESCALATION, where
            after = key(g)
            if after not in seen:
                seen.add(after)
                todo.append(after)
                assert len(seen) < (60_000 if notice_first else 5000), where          # a changed latch with an uncounted state: fail, do not hang
    assert len(seen) > 100 and checked > 10_000                      # the walk really ran
    assert any(s[0] for s in seen) and any(s[3] == CALM_RUN_FOR_ESCALATION and not s[0] for s in seen)
    assert max(len(s[2]) for s in seen) == windows
    assert any(s[7] for s in seen) == notice_first
    print(f"{len(seen)} states, {len(inputs)} kinds of reading, {checked} steps")
