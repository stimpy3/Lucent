"""Commitment credibility (brief, Problem 1): a 0..1 "check this promise" score, from the voice only.

A points checklist, not a trained model. We chose the points; nothing has checked them against whether
people paid (there are no payments to check against), so it is not a chance of payment. Start at 50 of
100, add and subtract, divide by 100. What was said does not count; the words only tell us that a promise
was made. No score for a distressed borrower. It changes no action: a low score never means pushing harder.
"""

START = 50
HEARD_S = 3                     # spoken seconds of a state before it counts
CALM_SHARE, CALM = 0.8, 20      # calm for at least this share of the spoken seconds
STRESSED, ANGRY, GIVING_UP = -10, -10, -20


def possibly_resigned(heard, low_yes=False):
    """Giving up may be why they agreed: mark the promise so a person checks it."""
    return low_yes or heard.get("resigned", 0) >= HEARD_S


def score(heard, *, low_yes=False, locked=False):
    """heard: {state: spoken seconds}. low_yes: the promise itself was said sounding low.
    -> {"score": 0..1 or None, "reasons": [plain words with their points]}."""
    total = sum(heard.values())
    if locked or heard.get("distressed", 0) >= HEARD_S:
        return {"score": None, "reasons": ["distressed or locked: not scored, a person takes over"]}
    if total < HEARD_S:
        return {"score": None, "reasons": ["too little speech heard"]}
    points = []
    if heard.get("calm", 0) >= CALM_SHARE * total:
        points.append((CALM, "sounded calm for most of the call"))
    if heard.get("stressed", 0) >= HEARD_S:
        points.append((STRESSED, f"sounded stressed for {heard['stressed']} s"))
    if heard.get("angry", 0) >= HEARD_S:
        points.append((ANGRY, f"sounded angry for {heard['angry']} s"))
    if possibly_resigned(heard, low_yes):
        points.append((GIVING_UP, "sounded possibly resigned"))
    return {"score": max(0, min(100, START + sum(p for p, _ in points))) / 100,
            "reasons": [f"{p:+d} {why}" for p, why in points] or ["nothing added or taken off"]}
