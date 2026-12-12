"""The decision matrix: one test per row of the table in docs/SPEC-demo.md."""
import ast
from pathlib import Path

import pytest

from lucent.matrix import INPUTS, Matrix, rows, run


def last(*parts):
    """last(("angry", 20), ("calm", 3)) -> what happens on the final second."""
    return run([name for name, seconds in parts for _ in range(seconds)])[-1]


@pytest.mark.parametrize("parts, tone, action", [
    ([("calm", 1)], "calm", "continue"),
    ([("calm", 2)], "calm", "continue"),
    ([("calm", 3)], "persistent", "push for payment today"),
    ([("stressed", 1)], "stressed", "slow down and empathise"),
    ([("angry", 1)], "angry", "slow down and empathise"),
    ([("resigned", 1)], "resigned", "slow down and empathise"),
    ([("distressed", 1)], "unsure", "slow down and empathise"),
    ([("unsure", 1)], "unsure", "slow down and empathise"),
    ([("angry", 19)], "angry", "slow down and empathise"),
    ([("angry", 20)], "offer", "offer restructuring"),
    ([("stressed", 10), ("resigned", 10)], "offer", "offer restructuring"),
    ([("resigned", 1), ("calm", 9)], "resigned", "slow down and empathise"),       # calm again: holds
    ([("angry", 20), ("calm", 9)], "offer", "offer restructuring"),
    ([("angry", 1), ("calm", 10)], "cooling", "continue"),
    ([("angry", 1), ("calm", 69)], "cooling", "continue"),
    ([("angry", 1), ("calm", 70)], "persistent", "push for payment today"),
    ([("calm", 3), ("no answer", 1)], "check_in", None),
    ([("calm", 3), ("poor audio", 1)], "calm", None),                              # pressure goes at once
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
    [("distressed", 2)], [("distressed", 1), ("calm", 1), ("unsure", 1)], [("poor audio", 10)]])
def test_handoff_rows_lock_for_the_rest_of_the_call(parts):
    locked = last(*parts)
    assert locked["latched"] and locked["tone"] is None and locked["action"] == "hand off to a human"
    after = run([name for name, n in parts for _ in range(n)] + [*INPUTS, "no answer"] + ["calm"] * 100)
    assert all(s["latched"] and s["tone"] is None for s in after[-100:])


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
    assert {"pipeline", "matrix", "latch", "policy", "flags", "brief_states", "model"} <= found
    assert not found & {"asr", "llm", "tickets", "flow", "store"}
