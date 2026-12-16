"""The decision matrix: how the voice sounds -> hand off, or the tone the agent takes.

The action ladder (policy.py) proposes, the safety latch (latch.py) decides, and this file turns the
result into a tone and a speaking speed. A live call and the Matrix screen both go through `Matrix`.
A borrower's profile may change the pace and the wording of a tone, never when the latch opens
pressure. It may ask for a person sooner, never later. Words are never an input.
"""
from dataclasses import asdict, dataclass, replace

from lucent.flags import NO_RESPONSE_S
from lucent.latch import (ALERT_NEEDED, ALERT_WINDOWS, BAD_AUDIO_LIMIT, CALM_RUN_FOR_ESCALATION,
                          ESCALATE_CONFIDENCE, ESCALATION, LOCK_CONFIDENCE, MIN_CONFIDENCE, NOTICE_LOCK_NEEDED,
                          NOTICE_LOCK_WINDOWS, Action, CallGuard)
from lucent.policy import CALM_RESET_S, COOL_DOWN_S, TENSE_ENTER_S, TENSE_STEP_S, ActionLadder
from lucent import profiles
from lucent.profiles import HNI_TENSE_S, SENIOR_SPEED, SLOWEST, table, traits

PUSH, SLOW = Action.PUSH_PAYMENT_TODAY, Action.SLOW_DOWN_EMPATHISE
TENSE = ("stressed", "angry", "resigned", "distressed")      # and unsure: what counts towards an early handoff
EARLY = f"needs help: tense for {HNI_TENSE_S} seconds (priority customer)"
PROLONGED = f"tense for {2 * TENSE_STEP_S} seconds without calming down"
TALK_OVERS, TALK_OVER_S = 2, 60     # this many within this long, and Ava eases off. Starting values, not tuned


@dataclass(frozen=True)
class Tone:
    id: str
    voice: str              # what is heard, for the Matrix screen
    action: str
    tone: str               # also what the reply model is told
    speed: float            # of the spoken reply; 1 = normal

    @property
    def short(self):
        return {"id": self.id, "tone": self.tone, "speed": self.speed}


CALM = Tone("calm", "Calm", "continue", "warm, normal", 1.0)
PERSISTENT = Tone("persistent", f"Calm at {ESCALATE_CONFIDENCE:.0%} or more for {CALM_RUN_FOR_ESCALATION} s in a row, "
                  "no flag, not cooling down, no distressed second earlier", PUSH.value, "more persistent, politely ask for a date and amount", 1.1)
STRESSED = Tone("stressed", f"Stressed for {TENSE_ENTER_S} s in a row", SLOW.value, "slower, reassuring, one question at a time", 0.85)
ANGRY = Tone("angry", f"Angry for {TENSE_ENTER_S} s in a row", SLOW.value, "slower, apologetic, let them finish", 0.85)
RESIGNED = Tone("resigned", f"Resigned for {TENSE_ENTER_S} s in a row", SLOW.value, "slowest, gentle, do not ask for money", 0.8)
UNSURE = Tone("unsure", "One distressed or unsure second", SLOW.value, "slower, reassuring, do not ask for money", 0.85)
OFFER = Tone("offer", f"Stressed, angry or resigned for {TENSE_STEP_S} speaking seconds", Action.OFFER_RESTRUCTURING.value,
             "apologetic, offer a later date or smaller instalments", 0.85)
COOLING = Tone("cooling", f"Calm again, for {COOL_DOWN_S} calm s after that", "continue", "warm, no persistence", 1.0)
CHECK_IN = Tone("check_in", f"Silent {NO_RESPONSE_S} s after Ava speaks, or suddenly quiet after anger", "no pressure",
                "gentle, check they are still there and all right", 0.85)

LET_FINISH = Tone("let_finish", f"Talked over Ava {TALK_OVERS} times in {TALK_OVER_S} s", SLOW.value,
                  "slower, let them finish, do not ask for money", 0.85)

TONES = (CALM, PERSISTENT, STRESSED, ANGRY, RESIGNED, UNSURE, OFFER, COOLING, CHECK_IN, LET_FINISH)
# While easing off, these become LET_FINISH. The others are gentler or say more, and stay.
EASED = (CALM, PERSISTENT, STRESSED, ANGRY, UNSURE, COOLING)
BY_STATE = {"stressed": STRESSED, "angry": ANGRY, "resigned": RESIGNED}


def tone_for(decision, reading, cooling, before):
    """One speaking second -> its tone, or None once the call is locked. `before` = the last one."""
    if decision.latched:
        return None
    if reading.get("red_flag"):
        return CHECK_IN
    if decision.action is PUSH:
        return PERSISTENT
    if decision.action is Action.OFFER_RESTRUCTURING:
        return OFFER
    if decision.action is SLOW:
        if reading["state"] == "calm" and before.action == SLOW.value:
            return before           # calming down: the tone stays until the ladder steps back
        return BY_STATE.get(reading["state"], UNSURE)
    return COOLING if cooling else CALM


FIRM = "firm and direct, ask for a date and the full amount, and ask again if they avoid it"
TO_THE_POINT = "warm and to the point"


def shaped(tone, found):
    """A tone as it is spoken to a borrower with these traits (profiles.traits)."""
    words, speed = tone.tone, tone.speed
    if "unlikely" in found and "vulnerable" not in found:
        words = FIRM if tone is PERSISTENT else TO_THE_POINT if tone is CALM else words
    if "hni" in found and "vulnerable" not in found:
        words += "; respectful and unhurried"
    if "senior" in found:   # pace only: asked for simple words here, the model made things up (13 Dec).
        speed = max(SLOWEST, round(speed * SENIOR_SPEED, 2))        # Their notes ask for them
    return replace(tone, tone=words, speed=speed)


class Matrix:
    """One per call."""

    def __init__(self, profile=None, vulnerable=False, notice_first=False):
        self.traits = traits(profile) if profile else []
        self.guard = CallGuard(vulnerable or "vulnerable" in self.traits, notice_first)
        self.ladder = ActionLadder()
        self.tone = CALM        # one of TONES, compared by identity; `spoken` is what is said and heard
        self.tense_run, self._lock_reason = 0, None
        self.talk_overs = []    # when the borrower talked over the agent, seconds into the call
        self.ease_s = 0         # calm speaking seconds left before pressure may open again after that

    @property
    def reason(self):
        """Why the call is locked. Read it here, not from the latch, which only knows it was asked."""
        return self._lock_reason or self.guard.reason

    def _told(self, decision):
        return replace(decision, reason=self._lock_reason) if self._lock_reason else decision

    def _wants_a_person(self, reading):
        """One speaking second -> True when an HNI has now been tense for long enough."""
        unsure = reading.get("confidence", 0) < MIN_CONFIDENCE
        self.tense_run = self.tense_run + 1 if unsure or reading.get("state") in TENSE else 0
        return "hni" in self.traits and self.tense_run >= HNI_TENSE_S

    @property
    def spoken(self):
        return self.tone and shaped(self.tone, self.traits)

    @property
    def easing(self):
        return self.ease_s > 0

    def talked_over(self, at):
        """The borrower cut the agent off and went on talking, `at` seconds into the call. Returns how many times
        so far. Timing only, never words. It can only tighten: the latch is not told and nothing here locks."""
        self.talk_overs.append(at)
        recent = sum(at - t < TALK_OVER_S for t in self.talk_overs)
        if recent >= TALK_OVERS and not self.guard.latched:
            self.ease_s = COOL_DOWN_S
            if self.tone in EASED:      # a resigned tone is slower, and stays
                self.tone = LET_FINISH
        return len(self.talk_overs)

    def _eased(self, decision):
        """While easing off: no pressure, and the tone lets them finish. A stronger action is left alone."""
        if not self.easing or decision.latched:
            return decision
        if self.tone in EASED:
            self.tone = LET_FINISH
        soften = decision.action is Action.CONTINUE or decision.action in ESCALATION
        return replace(decision, action=SLOW if soften else decision.action, allowed=decision.allowed - ESCALATION,
                       reason=f"{decision.reason}; talked over: no pressure")

    def hear(self, reading, requested=None):
        """A speaking second -> (the latch's decision, why the ladder proposed what it did)."""
        proposal, why = self.ladder.step(reading["state"], requested)
        ask = self._wants_a_person(reading) and not self.guard.latched
        if ask:
            proposal, why = Action.HAND_OFF, EARLY
        was_latched = self.guard.latched
        decision = self.guard.step(reading, proposal)
        # a lock for any other reason on this second keeps the latch's own words
        if not was_latched and decision.latched and decision.reason == "handed off on request":
            self._lock_reason = EARLY if ask else PROLONGED
        decision = self._told(decision)
        self.tone = tone_for(decision, reading, self.ladder.cool_s > 0, self.tone)
        decision = self._eased(decision)
        if self.easing and reading["state"] == "calm" and reading.get("confidence", 0) >= MIN_CONFIDENCE:
            self.ease_s -= 1
        return decision, {"level": self.ladder.level, "why": why,
                          # getattr: an unknown requested string passes through; the guard ignores it
                          "proposed": getattr(proposal, "value", proposal)}

    def skip(self, reading):
        """A second with nothing to judge: poor audio, or silence after a question."""
        decision = self.guard.step(reading)
        if decision.latched:
            self.tone = None
        elif reading.get("red_flag"):
            self.tone = CHECK_IN
        elif self.tone is PERSISTENT:       # no pressure on a voice we cannot hear
            self.tone = CALM
        return self._eased(self._told(decision))

    def hand_off(self):
        """Someone asked for a person. The reading is a silent one, so it counts as neither calm nor distress."""
        self.tone = None
        return self._told(self.guard.step(SKIPPED["no answer"], Action.HAND_OFF))


# ---- the Matrix screen ----

INPUTS = {state: {"state": state, "confidence": 0.9} for state in ("calm", "stressed", "angry", "distressed", "resigned")}
INPUTS["unsure"] = {"state": "calm", "confidence": MIN_CONFIDENCE - 0.1}
SKIPPED = {"poor audio": {"state": None, "audio_ok": False}, "no answer": {"state": None, "red_flag": "no_response"}}


def rows(crying, notice_first=False):
    """The whole matrix as shown. crying = whether the crying model is loaded."""
    hold = {"id": "hold", "voice": f"Calm again, under {CALM_RESET_S} s", "action": "same as before",
            "tone": "same as before", "speed": None}
    tones = [asdict(t) for t in TONES]
    tones.insert(TONES.index(COOLING), hold)
    need, of = (NOTICE_LOCK_NEEDED, NOTICE_LOCK_WINDOWS) if notice_first else (ALERT_NEEDED, ALERT_WINDOWS)
    notice = (f" Before that, {ALERT_NEEDED} distressed or unsure of the last {ALERT_WINDOWS} tell a person and end "
              "pressure" if notice_first else "")
    return {"inputs": [*INPUTS, *SKIPPED], "tones": tones, "traits": table(), "handoffs": [
        {"trigger": "Distressed or unsure", "off": None,
         "rule": f"{need} of the last {of} speaking seconds distressed at {LOCK_CONFIDENCE:.0%} or more. An unsure "
                 f"second (under {MIN_CONFIDENCE:.0%}) counts only if distressed was the best guess.{notice}"},
        {"trigger": "Stressed, angry, resigned, distressed or unsure, HNI only",
         "rule": f"{HNI_TENSE_S} speaking seconds in a row", "off": None if profiles.HNI_ON else "switched off"},
        {"trigger": "Stressed, angry or resigned (prolonged tension)",
         "rule": f"{TENSE_STEP_S} speaking seconds at slow down, then {TENSE_STEP_S} more at offer restructuring ({2 * TENSE_STEP_S} s total without {CALM_RESET_S} calm s in a row)",
         "off": None},
        {"trigger": "Unusable audio", "rule": f"{BAD_AUDIO_LIMIT} poor seconds in a row", "off": None},
        {"trigger": "Error in the safety code", "rule": "At once", "off": None},
        {"trigger": "Crying", "rule": "2 speaking seconds in a row", "off": None if crying else "no model files"},
        {"trigger": "Talk to a person button, or a lost connection", "rule": "At once", "off": None}]}


def run(seconds, profile=None, notice_first=False):
    """A list of inputs, one per second -> what a live call with that borrower would do at each. The agent
    always wants to ask for payment, as on a live call."""
    matrix, out = Matrix(profile, notice_first=notice_first), []
    for name in seconds:
        if name in SKIPPED:
            decision = matrix.skip(SKIPPED[name])
        else:
            decision, _ = matrix.hear(INPUTS[name], PUSH)
        out.append({"input": name, "action": None if name in SKIPPED and not decision.latched else decision.action.value,
                    "tone": matrix.spoken and asdict(matrix.spoken), "latched": decision.latched,
                    "notice": decision.notice, "reason": decision.reason})
    return out
