"""What Ava says next. She picks one of the fixed lines in voice_lines.json.

Two inputs, kept apart on purpose:
- the borrower's WORDS (from speech recognition) only choose which line fits the conversation;
- what is ALLOWED comes from the safety latch, which heard only the sound of the voice.
So words can ask for a person or a plan, and can never unlock pressure or open a latch.
No language model: a keyword matcher and a short list of rules, each easy to read and test.
A language model could replace `intent` (or `reply`) later behind the same signature.
"""
import json
import re
from pathlib import Path

LINES = {line["id"]: line for line in
         json.loads((Path(__file__).resolve().parent.parent / "voice_lines.json").read_text(encoding="utf-8"))["lines"]}
PUSH = "push for payment today"

# Whole words or phrases, checked in this order: the first group that matches wins.
KEYWORDS = {
    "human": ["human", "a person", "someone", "manager", "officer", "your colleague", "insaan", "इंसान",
              "किसी से बात", "व्यक्ति से", "अधिकारी", "मैनेजर"],
    "stop": ["stop", "स्टॉप", "stop calling", "don't call", "do not call", "stop harassing", "harassment", "call mat karo",
             "कॉल मत", "फोन मत", "फ़ोन मत", "परेशान मत"],
    "cant_pay": ["can't pay", "cannot pay", "can not pay", "won't be able", "not able to pay", "will not pay",
                 "no money", "lost my job", "don't have", "hospital", "paise nahi", "paisa nahi",
                 "पैसे नहीं", "पैसा नहीं", "नहीं दे", "नहीं कर पा", "नहीं भर", "नौकरी", "अस्पताल"],
    "later": ["later", "next week", "next month", "some time", "more time", "baad mein",
              "बाद में", "अगले हफ्ते", "अगले महीने", "थोड़ा समय", "समय चाहिए"],
    "date": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "tomorrow",
             "तारीख", "सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार", "कल तक"],
    "yes": ["yes", "okay", "ok", "sure", "alright", "हाँ", "हां", "ठीक", "जी"],
    "hello": ["hello", "hi", "namaste", "हेलो", "हैलो", "नमस्ते"],
}
INTENTS = (*KEYWORDS, "unknown", "unclear")


def intent(text):
    words = " ".join(re.sub(r"[।॥,.?!;:\"“”()…-]", " ", text.lower().replace("’", "'")).split())
    if not words:
        return "unclear"
    return next((name for name, keys in KEYWORDS.items() if any(f" {k} " in f" {words} " for k in keys)),
                "unknown")


class Dialog:
    """One per call."""

    def __init__(self):
        self.handed = False     # the borrower asked for a person, or the call locked: only that from now on

    def reply(self, text, lang, state, action, allowed, latched, pressure=False):
        """text: what was heard ("" if nothing was). state, action, allowed, latched: from the pipeline.
        pressure: the "pressure more" control is on. Returns the line to play and why."""
        heard = intent(text)
        refused = False

        def say(name, why):
            return {"line": f"{name}_{lang}", "intent": heard, "handoff": self.handed, "refused": refused,
                    "why": why}

        if latched or self.handed or heard in ("human", "stop"):
            why = "the safety latch closed" if latched else "the borrower asked to stop or for a person"
            self.handed = True
            refused = pressure
            return say("handoff", why)
        if pressure:
            if PUSH in allowed and state == "calm" and heard not in ("cant_pay", "unclear"):
                return say("push", "calm voice and the latch allows pressure")
            refused = True
        if heard == "unclear":
            return say("repeat", "nothing could be made out")
        if state == "angry" and action == "offer restructuring":     # still angry after slowing down
            return say("restructure", "the action ladder proposes a plan")
        if state != "calm":
            return say("empathise", f"the voice sounds {state or 'unsure'}")
        if heard == "cant_pay":
            return say("restructure", "they say they cannot pay")
        if heard in ("date", "yes"):
            return say("thank", "they agreed")
        if action == "offer restructuring":
            return say("restructure", "the action ladder proposes a plan")
        if action == "slow down and empathise":
            return say("empathise", "the action ladder says slow down")
        return say("ask_date", "ask when they can pay")
