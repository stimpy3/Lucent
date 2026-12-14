"""Speech recognition: what the borrower said, so the agent can answer.

Whisper through `transformers`. The text goes to lucent/llm.py and nowhere else: the emotion model, the
readings and the safety latch never see it. The model is downloaded once:
    python -m lucent.asr
"""
import sys

import numpy as np
import torch

from lucent.model import SR

MIN_S = 0.3


class Recognizer:
    def __init__(self, size="base", device=None, local_only=True):
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        name = f"openai/whisper-{size}"
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.processor = WhisperProcessor.from_pretrained(name, local_files_only=local_only)
        self.model = WhisperForConditionalGeneration.from_pretrained(name, local_files_only=local_only)
        self.model = self.model.to(self.dev).eval()
        self.name = f"Whisper {size}"

    @torch.no_grad()
    def text(self, audio, lang="en"):
        """16 kHz mono float32 -> what was said ("" for a clip too short to hold a word). lang: the call's, en or hi."""
        if len(audio) < MIN_S * SR:
            return ""
        x = self.processor(np.asarray(audio, np.float32), sampling_rate=SR, return_tensors="pt")
        ids = self.model.generate(x.input_features.to(self.dev), language=lang, task="transcribe", max_new_tokens=96)
        return self.processor.batch_decode(ids, skip_special_tokens=True)[0].strip()


def make_recognizer(size, device=None):
    """The recogniser, or None when the model has not been downloaded."""
    try:
        return Recognizer(size, device)
    except OSError:
        return None


if __name__ == "__main__":
    Recognizer(sys.argv[1] if len(sys.argv) > 1 else "base", local_only=False)
    print("ready")
