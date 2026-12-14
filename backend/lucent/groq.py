"""Groq's hosted gpt-oss-120b, used for one thing: reading what a borrower's reply means (agent.judge).

Sarvam still hears, words and speaks. Without GROQ_API_KEY, Sarvam reads the replies as well. It sends the
borrower's words, not their audio, to a second company. The voice states and the safety latch never use it.
A call cannot wait, so on any error (a rate limit too) the reply goes straight to the fallback.
"""
import json
import urllib.request

URL = "https://api.groq.com/openai/v1/chat/completions"
CHAT_MODEL = "openai/gpt-oss-120b"
TIMEOUT_S = 4


class Groq:
    name = "Groq"

    def __init__(self, key, fallback=None):
        self._key, self.fallback = key, fallback        # fallback: another chat model, or None

    def chat(self, messages):
        try:
            body = {"model": CHAT_MODEL, "messages": messages, "temperature": 0, "reasoning_effort": "low",
                    "max_completion_tokens": 600}
            req = urllib.request.Request(URL, json.dumps(body).encode(), {
                "Content-Type": "application/json", "Authorization": f"Bearer {self._key}",
                "User-Agent": "python-client/1.0"})        # the default agent is refused
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                out = (json.load(r)["choices"][0]["message"]["content"] or "").strip()
            if not out:
                raise ValueError("no answer")
            return out
        except Exception:  # noqa: BLE001 - no internet, no quota or a bad reply must not lose the turn
            if self.fallback is None:
                raise
            return self.fallback.chat(messages)
