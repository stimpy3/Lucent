"""Several chat models in order: the first that answers wins. Sarvam and Groq are hosted; Ollama on this laptop is
the last one, for when neither can be reached. None of them decides anything about the voice state or the latch.
"""
import logging

log = logging.getLogger("lucent")


class Backup:
    def __init__(self, *models):
        self.models = [m for m in models if m is not None]
        self.name = " > ".join(m.name for m in self.models)

    def chat(self, messages):
        error = ValueError("no chat model")
        for model in self.models:
            try:
                out = model.chat(messages)
                if out:
                    return out
                error = ValueError("no answer")
            except Exception as e:  # noqa: BLE001 - the next one may answer
                error = e
            log.warning("no answer from %s: %s", model.name, type(error).__name__)
        raise error
