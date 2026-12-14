"""What Ava says next. She picks one of the fixed lines in voice_lines.json.

Two inputs, kept apart on purpose:
- the borrower's WORDS only choose which line fits the conversation. A language model reads the whole
  sentence and gives one label (agent.judge); there is no keyword matching on what the borrower says, so
  without the model Ava understands no words and only asks again;
- what is ALLOWED comes from the safety latch, which heard only the sound of the voice.
So words can ask for a person or a plan, and can never unlock pressure or open a latch.
"""
import json
from pathlib import Path

LINES = {line["id"]: line for line in
         json.loads((Path(__file__).resolve().parent.parent / "voice_lines.json").read_text(encoding="utf-8"))["lines"]}
PUSH = "push for payment today"

class Dialog:
    """One per call."""

    def __init__(self):
        self.handed = False     # the borrower asked for a person, or the call locked: only that from now on

    def reply(self, text, lang, state, action, allowed, latched, pressure=False, label=None):
        """text: what was heard ("" if nothing was). state, action, allowed, latched: from the pipeline.
        pressure: the "pressure more" control is on. label: agent.judge on the words, or None when it cannot be
        told. Returns the line to play and why."""
        refused = False

        def say(name, why):
            return {"line": f"{name}_{lang}", "handoff": self.handed, "refused": refused,
                    "why": why}

        if latched or self.handed or label == "person":
            why = "the safety latch closed" if latched else "the borrower asked to stop or for a person"
            self.handed = True
            refused = pressure
            return say("handoff", why)
        if pressure:
            if PUSH in allowed and state == "calm" and text and label not in ("no", "later"):
                return say("push", "calm voice and the latch allows pressure")
            refused = True
        if not text:
            return say("repeat", "nothing could be made out")
        if state == "angry" and action == "offer restructuring":     # still angry after slowing down
            return say("restructure", "the action ladder proposes a plan")
        if state != "calm":
            return say("empathise", f"the voice sounds {state or 'unsure'}")
        if label == "no":
            return say("restructure", "they say they cannot pay")
        if label in ("date", "yes"):
            return say("thank", "they agreed")
        if action == "offer restructuring":
            return say("restructure", "the action ladder proposes a plan")
        if action == "slow down and empathise":
            return say("empathise", "the action ladder says slow down")
        return say("ask_date", "ask when they can pay")
