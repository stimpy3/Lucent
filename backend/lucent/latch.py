"""Safety latch and action picker for one call.

The promise (brief, Problem 1): no input may produce an escalation action once distress or
vulnerability is detected. Here that is enforced in one place, `CallGuard.step`, which every
action passes through, whatever proposed it (the action picker, a bot script, the feedback loop,
or anything added later).

How it works, in plain words:
- Every ~1 s the model sends one reading for the last ~3 s of audio: state, confidence,
  audio OK or not, red flag or not.
- A window is "bad" if it is clearly distressed (LOCK_CONFIDENCE or more), or if it cannot be judged: missing,
  broken, nonsense, or unsure with distressed as the best guess (15 Dec).
- 3 bad windows out of the last 5 -> the latch closes. A crying red flag closes it at once.
- With notice_first (off unless asked for): 3 of the last 5 distressed or unsure windows, at any confidence, only
  give a notice (tell a person; no more pressure), and the latch closes at 6 bad of the last 8.
- Poor audio is skipped, like silence: it is not a bad window, but no pressure is allowed while it
  lasts. BAD_AUDIO_LIMIT poor windows with no good one between them close the latch.
- Resigned, sudden calm after anger and silence after a question are noted and shown. They block
  pressure but do not close the latch (whether they should is undecided; see LOCKING_*).
- Once closed: hand off to a human, every time, until the call ends. Nothing reopens it.
- Before closing: escalation ("push for payment today", "warn about consequences") is only
  allowed after 5 calm, confident windows in a row. Angry, stressed or unsure blocks it.
- One confident distressed window ends escalation for the rest of the call, however calm they sound
  afterwards. It does not close the latch, so it adds no handoffs.
- A borrower recorded as vulnerable never gets an escalation, however calm they sound.
- Any error inside the guard closes the latch (fail safe). `step` never raises.

The full call desk (commit 4b29ad2) has an older copy of these rules (frontend/src/lib/guard.ts).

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
# What closes the latch by itself. "resigned", "sudden_calm" and "no_response" are left out on purpose
# (10 Dec): they are detected and shown, and whether they lock is undecided. Add them here and in
# (in the full call desk, in guard.ts too) to make them lock.
LOCKING_STATES = ("distressed",)
LOCKING_FLAGS = ("crying",)

# Starting values; set on validation data (Day 6), tuned for patience (14 Dec).
MIN_CONFIDENCE = 0.5          # below this a window is "unsure"
ESCALATE_CONFIDENCE = 0.7     # calm windows need at least this to allow escalation
ALERT_WINDOWS = 5             # look at the last 5 windows ...
ALERT_NEEDED = 3              # ... 3 bad ones close the latch
LOCK_CONFIDENCE = 0.7         # a distressed window below this does not count towards the lock
NOTICE_LOCK_WINDOWS = 8       # with notice_first: the lock looks at this many ...
NOTICE_LOCK_NEEDED = 6        # ... and needs this many bad ones. Both chosen on 50 call tapes
CALM_RUN_FOR_ESCALATION = 5   # calm windows in a row before escalation is allowed
BAD_AUDIO_LIMIT = 10          # poor-audio windows (~seconds) in a row that hand off; to be tested


@dataclass(frozen=True)
class Window:
    """One cleaned-up reading. state is None when the reading was unusable."""
    state: str | None
    confidence: float
    red_flag: str | None
    unsure_reason: str | None
    bad_audio: bool = False     # poor audio: skipped
    silent: bool = False        # silence after a question: noted, nothing was heard to judge
    guess: str | None = None    # the best guess of a window too unsure to have a state


@dataclass(frozen=True)
class Decision:
    action: Action
    latched: bool
    reason: str
    allowed: frozenset          # actions the UI may show as available (others greyed out)
    notice: bool = False        # a person has been told; the call goes on


def _counts(w):
    """Does this window count towards the lock? Clearly distressed, or nothing that rules distress out."""
    if w.state in LOCKING_STATES:
        return w.confidence >= LOCK_CONFIDENCE
    return w.state is None and w.guess in (None, *LOCKING_STATES)


def _clean(reading) -> Window:
    """Turn anything (dict, None, junk) into a Window. Never raises."""
    try:
        if not isinstance(reading, dict):
            return Window(None, 0.0, None, "missing or broken reading")
        flag = reading.get("red_flag")
        flag = flag if isinstance(flag, str) and flag in RED_FLAGS else None
        state = reading.get("state")
        conf = reading.get("confidence")
        if reading.get("audio_ok", True) is False:
            return Window(None, 0.0, flag, "poor audio", bad_audio=True)
        if state is None and flag == "no_response":
            return Window(None, 0.0, flag, "no response", silent=True)
        if state not in STATES:
            return Window(None, 0.0, flag, "unknown state")
        if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not math.isfinite(conf) \
                or not 0.0 <= conf <= 1.0:
            return Window(None, 0.0, flag, "nonsense confidence")
        if reading.get("audio_ok", True) is not True:
            return Window(None, float(conf), flag, "unreadable audio flag")
        if conf < MIN_CONFIDENCE:
            return Window(None, float(conf), flag, "low confidence", guess=state)
        return Window(state, float(conf), flag, None)
    except Exception:  # noqa: BLE001 - any surprise counts as unsure
        return Window(None, 0.0, None, "reading could not be read")


class CallGuard:
    """One per call. Create a new one for the next call; there is no reset."""

    __slots__ = ("_latched", "_reason", "_recent", "_calm_run", "_steps", "_vulnerable", "_bad_audio_run",
                 "_distress_heard", "_notice_first", "_noticed", "_heard")

    def __init__(self, vulnerable=False, notice_first=False):
        object.__setattr__(self, "_vulnerable", bool(vulnerable))
        object.__setattr__(self, "_latched", False)
        object.__setattr__(self, "_reason", "")
        object.__setattr__(self, "_notice_first", bool(notice_first))
        object.__setattr__(self, "_noticed", False)
        object.__setattr__(self, "_recent", deque(maxlen=NOTICE_LOCK_WINDOWS if notice_first else ALERT_WINDOWS))
        object.__setattr__(self, "_heard", deque(maxlen=ALERT_WINDOWS))     # for the notice: any distressed or unsure
        object.__setattr__(self, "_calm_run", 0)
        object.__setattr__(self, "_steps", 0)
        object.__setattr__(self, "_bad_audio_run", 0)
        object.__setattr__(self, "_distress_heard", False)

    def __setattr__(self, name, value):
        # Only the guard's own methods may change its state, and never "un-latch".
        if name == "_latched" and getattr(self, "_latched", False) and value is not True:
            raise AttributeError("the latch cannot be opened")
        if name == "_distress_heard" and getattr(self, "_distress_heard", False) and value is not True:
            raise AttributeError("distress, once heard, is not forgotten")
        if name == "_noticed" and getattr(self, "_noticed", False) and value is not True:
            raise AttributeError("a notice is not taken back")
        if name in ("_vulnerable", "_notice_first"):
            raise AttributeError("set when the call starts, never changed")
        object.__setattr__(self, name, value)

    @property
    def latched(self) -> bool:
        return self._latched

    @property
    def distress_heard(self) -> bool:
        """Distressed at any time in this call: no escalation from then on."""
        return self._distress_heard

    @property
    def notice(self) -> bool:
        """A person has been told about this call (notice_first only). Never taken back."""
        return self._noticed

    @property
    def no_pressure(self) -> bool:
        """Pressure is over for the rest of the call: distress was heard, or a person has been told."""
        return self._distress_heard or self._noticed

    @property
    def reason(self) -> str:
        return self._reason

    def _close(self, reason: str):
        if not self._latched:
            object.__setattr__(self, "_reason", reason)
            object.__setattr__(self, "_latched", True)

    def note(self, reading):
        """A reading that is not acted on (the warm-up). It cannot lock or count as calm; if it reads distressed,
        pressure is over for this call, as after step(). Never raises."""
        if _clean(reading).state in LOCKING_STATES:
            self._distress_heard = True

    def step(self, reading, requested: Action | str | None = None) -> Decision:
        """Feed one reading; get the action. `requested` is what the bot script wants to do
        (e.g. push for payment); the guard allows it only if safe. Never raises."""
        try:
            return self._step(reading, requested)
        except Exception as e:  # noqa: BLE001 - fail safe
            self._close(f"internal error: {type(e).__name__}")
            return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}), self._noticed)

    def _step(self, reading, requested) -> Decision:
        self._steps += 1
        if self._latched:
            return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}), self._noticed)

        w = _clean(reading)
        if w.state in LOCKING_STATES:
            self._distress_heard = True
        if not w.silent:
            self._bad_audio_run = self._bad_audio_run + 1 if w.bad_audio else 0
        if not (w.bad_audio or w.silent):       # those two are skipped, not counted as bad
            self._recent.append(_counts(w))
            if self._notice_first:
                self._heard.append(w.state in LOCKING_STATES or w.state is None)
        if self._notice_first and sum(self._heard) >= ALERT_NEEDED:
            self._noticed = True
        calm = w.state == "calm" and w.confidence >= ESCALATE_CONFIDENCE and not w.red_flag
        self._calm_run = self._calm_run + 1 if calm else 0

        # 1) a locking red flag: close at once
        if w.red_flag in LOCKING_FLAGS:
            self._close(f"red flag: {w.red_flag}")
        # 2) enough bad windows out of the recent window history
        elif sum(self._recent) >= (NOTICE_LOCK_NEEDED if self._notice_first else ALERT_NEEDED):
            need, of = ((NOTICE_LOCK_NEEDED, NOTICE_LOCK_WINDOWS) if self._notice_first
                        else (ALERT_NEEDED, ALERT_WINDOWS))
            self._close(f"distress or unsure in {need} of the last {of} windows")
        # 3) the audio has been unusable for too long to know anything
        elif self._bad_audio_run >= BAD_AUDIO_LIMIT:
            self._close(f"poor audio for {BAD_AUDIO_LIMIT} windows")
        if self._latched:
            return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}), self._noticed)

        # 4) not latched: choose the action
        allowed = {Action.CONTINUE, Action.SLOW_DOWN_EMPATHISE, Action.OFFER_RESTRUCTURING, Action.HAND_OFF}
        if self._calm_run >= CALM_RUN_FOR_ESCALATION and not (self._vulnerable or self.no_pressure):
            allowed |= ESCALATION
        allowed = frozenset(allowed)

        if w.state in ("angry", "stressed", "distressed", "resigned") or w.state is None:
            default, why = Action.SLOW_DOWN_EMPATHISE, f"{w.state or w.unsure_reason}: slow down"
        else:
            default, why = Action.CONTINUE, "calm"
        if w.red_flag:      # not a locking one, or the latch would have closed
            why += f"; {w.red_flag} noted, not locked"

        try:
            req = Action(requested) if requested is not None else None
        except ValueError:
            req = None
        if req is not None and req in allowed:
            if req is Action.HAND_OFF:
                self._close("handed off on request")
                return Decision(Action.HAND_OFF, True, self._reason, frozenset({Action.HAND_OFF}), self._noticed)
            return Decision(req, False, "requested and allowed", allowed, self._noticed)
        if self._vulnerable:
            why += "; vulnerable borrower: no pressure"
        if self._distress_heard:
            why += "; distress heard earlier: no pressure"
        if self._noticed:
            why += "; a person has been told: no pressure"
        if req is not None:
            why += f"; '{req.value}' blocked"
        return Decision(default, False, why, allowed, self._noticed)
