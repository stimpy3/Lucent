"""How Ava sounds: her tone and speed, from how the borrower sounds and who they are.

It changes the wording and pace of a line, never which line is said or what is allowed. The values are the
ones in the decision matrix of origin/demo/soumil.
"""
FIRM = "firm and direct, ask for a date and the full amount"


def tone_for(state, action, traits=()):
    """state: the voice model's. action: the action ladder's step. -> (tone in words, speaking speed)."""
    if action == "offer restructuring":
        words, speed = "apologetic, offer a later date or smaller instalments", 0.85
    elif state == "calm" and action == "push for payment today":
        words, speed = "more persistent, politely ask for a date and amount", 1.1
    elif state == "calm" and action in (None, "continue"):
        words, speed = "warm, normal", 1.0
    else:
        words, speed = {"stressed": ("slower, reassuring, one question at a time", 0.85),
                        "angry": ("slower, apologetic, let them finish", 0.85),
                        "resigned": ("slowest, gentle, do not ask for money", 0.8),
                        "calm": ("slower, reassuring", 0.85)}.get(state, ("slower, reassuring, do not ask for money", 0.85))
    if "unlikely" in traits and words.startswith("more persistent"):
        words = FIRM
    return words, speed
