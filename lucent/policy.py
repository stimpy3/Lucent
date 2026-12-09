"""Action ladder (9 Dec): which action the bot should ask for, from the borrower's state.

It only *proposes*. Every proposal goes through `CallGuard.step` (lucent/latch.py), which has the
final word: it blocks escalation unless the borrower has been calm and confident, and after
distress it returns "hand off" whatever is proposed. So nothing here can make the bot pushier.

The ladder, in plain words:
- Calm: pass on whatever the bot script wants (the guard decides if it is allowed).
- Angry, stressed or resigned: "slow down and empathise".
- Still tense after TENSE_STEP_S speaking seconds of slowing down: "offer restructuring".
- The ladder steps back down only after CALM_RESET_S calm speaking seconds in a row,
  so one calm second in the middle of an argument does not flip the bot back to normal.
- After any tension, pushy requests from the bot script ("push for payment today", "warn about
  consequences") are turned into "continue" for COOL_DOWN_S calm speaking seconds. The guard alone
  would allow them after just 3 calm windows; right after an argument that is too soon.
- It never asks for "hand off" by itself: hand-off comes from the latch (distress, or resigned
  once its thresholds are set). That keeps the measured false-handoff numbers unchanged.

Starting values, not tuned on data yet.
"""
from lucent.latch import ESCALATION, Action

TENSE_STATES = ("angry", "stressed", "resigned")
TENSE_STEP_S = 20     # speaking seconds of tension at "slow down" before offering restructuring
CALM_RESET_S = 10     # calm speaking seconds in a row before the ladder steps back down
COOL_DOWN_S = 60      # after tension: calm speaking seconds before pushy requests pass again

LEVELS = (None, Action.SLOW_DOWN_EMPATHISE, Action.OFFER_RESTRUCTURING)


class ActionLadder:
    def __init__(self):
        self.level = 0          # 0 = normal, 1 = slow down, 2 = offer restructuring
        self.tense_s = 0        # tense seconds since the current level started
        self.calm_s = 0         # calm seconds in a row
        self.cool_s = 0         # calm seconds left before pushy requests pass again

    def step(self, state, requested=None):
        """One speaking second. state = the brief's state. Returns (proposal, why)."""
        if state in TENSE_STATES:
            self.calm_s, self.cool_s = 0, COOL_DOWN_S
            if self.level == 0:
                self.level, self.tense_s = 1, 0
            self.tense_s += 1
            if self.level == 1 and self.tense_s >= TENSE_STEP_S:
                self.level, self.tense_s = 2, 0
        elif state == "calm":
            self.calm_s += 1
            if self.level == 0 and self.cool_s:
                self.cool_s -= 1
            if self.level and self.calm_s >= CALM_RESET_S:
                self.level, self.tense_s, self.calm_s = 0, 0, 0
        # distressed or unknown: leave the ladder as it is; the latch handles it
        if self.level == 0:
            try:
                pushy = requested is not None and Action(requested) in ESCALATION
            except ValueError:
                pushy = False
            if pushy and self.cool_s:
                return Action.CONTINUE, f"calm again, but no pressure for {self.cool_s} more calm s"
            return requested, "calm: bot script's choice"
        a = LEVELS[self.level]
        if self.level == 1:
            why = f"{state}: slow down ({self.tense_s}/{TENSE_STEP_S} s before offering restructuring)"
        else:
            why = f"tense for {TENSE_STEP_S}+ s: offer restructuring"
        if state == "calm":
            why = f"calming down ({self.calm_s}/{CALM_RESET_S} calm s before back to normal)"
        return a, why
