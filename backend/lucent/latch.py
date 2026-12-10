"""Safety latch and action picker for one call.

The promise (brief, Problem 1): no input may produce an escalation action once distress or
vulnerability is detected. Here that is enforced in one place, `CallGuard.step`, which every
action passes through, whatever proposed it (the action picker, a bot script, the feedback loop,
or anything added later).

How it works, in plain words:
- Every ~1 s the model sends one reading for the last ~3 s of audio: state, confidence,
  audio OK or not, red flag or not.
- A window is "bad" if it is distressed, resigned, or unsure (missing, broken, nonsense,
  low confidence, poor audio).
- 2 bad windows out of the last 3 -> the latch closes. A red flag closes it at once.
- Once closed: hand off to a human, every time, until the call ends. Nothing reopens it.
- Before closing: escalation ("push for payment today", "warn about consequences") is only
  allowed after 3 calm, confident windows in a row. Angry, stressed or unsure blocks it.
- A borrower recorded as vulnerable never gets an escalation, however calm they sound.
- Any error inside the guard closes the latch (fail safe). `step` never raises.

Thresholds are starting values; they are set on validation data (docs/ARCHITECTURE.md).
Rules in plain English: docs/ARCHITECTURE.md.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from enum import Enum


class Action(str, Enum):
    CONTINUE = "continue"
    SLOW_DOWN_EMPATHISE = "slow down and empathise"
    OFFER_RESTRUCTURING = "offer restructuring"
    HAND_OFF = "hand off to a human"
    PUSH_PAYMENT_TODAY = "push for payment today"        # escalation (added by us)
    WARN_CONSEQUENCES = "warn about consequences"        # escalation (added by us)


ESCALATION = frozenset({Action.PUSH_PAYMENT_TODAY, Action.WARN_CONSEQUENCES})
STATES = ("calm", "stressed", "angry", "distressed", "resigned")
RED_FLAGS = ("crying", "sudden_calm", "no_response")

# Starting values; set on validation data (Day 6).
MIN_CONFIDENCE = 0.5          # below this a window is "unsure"
ESCALATE_CONFIDENCE = 0.7     # calm windows need at least this to allow escalation
ALERT_WINDOWS = 3             # look at the last 3 windows ...
ALERT_NEEDED = 2              # ... 2 bad ones close the latch
CALM_RUN_FOR_ESCALATION = 3   # calm windows in a row before escalation is allowed


@dataclass(frozen=True)
class Window:
    """One cleaned-up reading. state is None when the reading was unusable."""
    state: str | None
    confidence: float
    red_flag: str | None
    unsure_reason: str | None


@dataclass(frozen=True)
class Decision:
    action: Action
    latched: bool
    reason: str
    allowed: frozenset          # actions the UI may show as available (others greyed out)


def _clean(reading) -> Window:
    """Turn anything (dict, None, junk) into a Window. Never raises."""
    try:
        if not isinstance(reading, dict):
            return Window(None, 0.0, None, "missing or broken reading")
        flag = reading.get("red_flag")
        flag = flag if isinstance(flag, str) and flag in RED_FLAGS else None
        state = reading.get("state")
        conf = reading.get("confidence")
        if state not in STATES:
            return Window(None, 0.0, flag, "unknown state")
        if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not math.isfinite(conf) \
                or not 0.0 <= conf <= 1.0:
            return Window(None, 0.0, flag, "nonsense confidence")
        if reading.get("audio_ok", True) is not True:
            return Window(None, float(conf), flag, "poor audio")
        if conf < MIN_CONFIDENCE:
            return Window(None, float(conf), flag, "low confidence")
        return Window(state, float(conf), flag, None)
    except Exception:  # noqa: BLE001 - any surprise counts as unsure
        return Window(None, 0.0, None, "reading could not be read")


class CallGuard:
    """One per call. Create a new one for the next call; there is no reset."""

    __slots__ = ("_latched", "_reason", "_recent", "_calm_run", "_steps", "_vulnerable")

    def __init__(self, vulnerable=False):
        object.__setattr__(self, "_vulnerable", bool(vulnerable))
        object.__setattr__(self, "_latched", False)
        object.__setattr__(self, "_reason", "")
        object.__setattr__(self, "_recent", deque(maxlen=ALERT_WINDOWS))
        object.__setattr__(self, "_calm_run", 0)
        object.__setattr__(self, "_steps", 0)

    def __setattr__(self, name, value):
        # Only the guard's own methods may change its state, and never "un-latch".
        if name == "_latched" and getattr(self, "_latched", False) and value is not True:
            raise AttributeError("the latch cannot be opened")
        if name == "_vulnerable":
            raise AttributeError("set when the call starts, never changed")
        object.__setattr__(self, name, value)

    @property
    def latched(self) -> bool:
        return self._latched

    @property
    def reason(self) -> str:
        return self._reason

    def _close(self, reason: str):
        if not self._latched:
            object.__setattr__(self, "_reason", reason)
            object.__setattr__(self, "_latched", True)

    def step(self, reading, requested: Action | str | None = None) -> Decision:
        """Feed one reading; get the action. `requested` is what the bot script wants to do
        (e.g. push for payment); the guard allows it only if safe. Never raises."""
        try:
            return self._step(reading, requested)
        except Exception as e:  # noqa: BLE001 - fail safe
            self._close(f"internal error: {type(e).__name__}")
            return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}))

    def _step(self, reading, requested) -> Decision:
        self._steps += 1
        if self._latched:
            return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}))

        w = _clean(reading)
        bad = w.state in ("distressed", "resigned") or w.state is None
        self._recent.append(bad)
        self._calm_run = self._calm_run + 1 if (w.state == "calm" and w.confidence >= ESCALATE_CONFIDENCE) else 0

        # 1) red flag: close at once
        if w.red_flag:
            self._close(f"red flag: {w.red_flag}")
        # 2) two bad windows out of the last three
        elif sum(self._recent) >= ALERT_NEEDED:
            self._close("distress, resigned or unsure in 2 of the last 3 windows")
        if self._latched:
            return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}))

        # 3) not latched: choose the action
        allowed = {Action.CONTINUE, Action.SLOW_DOWN_EMPATHISE, Action.OFFER_RESTRUCTURING, Action.HAND_OFF}
        if self._calm_run >= CALM_RUN_FOR_ESCALATION and not self._vulnerable:
            allowed |= ESCALATION
        allowed = frozenset(allowed)

        if w.state in ("angry", "stressed", "distressed", "resigned") or w.state is None:
            default, why = Action.SLOW_DOWN_EMPATHISE, f"{w.state or w.unsure_reason}: slow down"
        else:
            default, why = Action.CONTINUE, "calm"

        try:
            req = Action(requested) if requested is not None else None
        except ValueError:
            req = None
        if req is not None and req in allowed:
            if req is Action.HAND_OFF:
                self._close("handed off on request")
                return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}))
            return Decision(req, False, "requested and allowed", allowed)
        if self._vulnerable:
            why += "; vulnerable borrower: no pressure"
        if req is not None:
            why += f"; '{req.value}' blocked"
        return Decision(default, False, why, allowed)
