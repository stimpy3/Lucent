"""The agent's words, from a small local model on Ollama.

It is given the conversation and, on a live call, the tone the matrix chose. It decides nothing: the
state, the tone and the handoff come from the voice alone (lucent/latch.py).
"""
import os
import re

import httpx

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:1.5b")
BORROWER, OVERDUE = "Demo borrower", 5000        # fictional
LATEST_DAYS = 10        # the latest pay date the lender allows, counted from the day of the call
KEPT_LINES = 12         # older lines are dropped: the model is small

def prompt_for(borrower=None):
    """The reply model's instructions. borrower: a lucent/profiles.py row, or None for the plain demo call."""
    about = f"about a late loan instalment\nof {OVERDUE} rupees." if borrower is None else (
        f"about a late {borrower.loan_type} instalment.\n{borrower.overdue} rupees are overdue, "
        f"by {borrower.days_late} days.")
    prompt = f"""You are Ava, a polite phone agent for a lender, calling a borrower {about}
This is spoken aloud: answer in one or two short, plain sentences, with no lists, symbols or emojis.
If asked who you are, say you are Ava, an AI assistant calling about their loan.
Ask at most one question. Never threaten. Never ask for account, card or personal details.
If they give a date, thank them and confirm it. If they cannot pay, say you are sorry, do not ask for
payment, and ask whether a later date or smaller instalments would help.
A promise to pay is not a payment yet: thank them for the date, not for paying.
Never invent other amounts or dates."""
    if borrower:    # no history in here. Telling it not to mention any made it invent some (13 Dec)
        prompt += f"\n{borrower.notes}"
    return prompt


PROMPT = prompt_for()


# The model sometimes says "Mr. [Borrower's Name]" or makes a name up. Telling it not to did not help
# (3 of 60 replies before, 4 of 60 after, 13 Dec), so names are taken out of what it wrote.
NAMES = re.compile(r",?\s*(?:(?:Mr|Ms|Mrs|Miss)\b\.?/?\s*)+(?:\[[^\]]*\]|[A-Z][a-z]+)?|,?\s*\[[^\]]*\]")

# Fixed lines, never written by the model
GREETING = "Hello, this is Ava calling about your loan. This call is assisted by AI. Is this a good time to talk?"
NOT_HEARD = "Sorry, I did not catch that. Could you say it again?"
CHECK_IN = "Are you still there? Please take your time."
NO_ANSWER = "I cannot hear you, so I will call you another time. Goodbye."
HANDOFF = "I am connecting you to a person from our team now. Please stay on the line."


class ReplyError(Exception):
    """Ollama could not answer; the message says what to do about it."""


def warm():
    """Load the model now, so that the first reply is not slow. Returns what to do if that fails, or None."""
    try:
        r = httpx.post(f"{URL}/api/generate", json={"model": MODEL, "keep_alive": "30m"}, timeout=60)
        return None if r.is_success else f"get the model with: ollama pull {MODEL}"
    except httpx.TransportError:
        return "start Ollama with: ollama serve"


def ask(prompt, messages, temperature, shape=None, timeout=60):
    """One answer from the model. shape: a JSON schema it has to follow."""
    try:
        r = httpx.post(f"{URL}/api/chat", timeout=timeout, json={
            "model": MODEL, "stream": False, "keep_alive": "30m", **({"format": shape} if shape else {}),
            "options": {"temperature": temperature, "num_predict": 80},
            "messages": [{"role": "system", "content": prompt}, *messages]})
    except httpx.TransportError as e:
        raise ReplyError("Ollama is not answering. Start it with: ollama serve") from e
    if r.status_code == 404:
        raise ReplyError(f"Ollama does not have {MODEL}. Get it with: ollama pull {MODEL}")
    r.raise_for_status()
    return r.json()["message"]["content"]


class Local:
    """The model on Ollama with the same chat() as lucent/sarvam.py and lucent/groq.py, to stand in for them."""
    name = "Ollama"

    def chat(self, messages):
        system, *turns = messages
        return ask(system["content"], turns, temperature=0.3, timeout=15).strip()      # a call cannot wait long


def reply(history, tone=None, borrower=None):
    """history: [{"role": "user" or "assistant", "content": ...}] -> the agent's next line."""
    prompt = prompt_for(borrower)
    if tone:
        prompt += f"\n\nThe borrower's voice calls for this tone, and your next reply must show it: {tone}."
    return NAMES.sub("", ask(prompt, history[-KEPT_LINES:], temperature=0.4)).strip()
