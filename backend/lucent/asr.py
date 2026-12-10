"""Speech recognition for Ava: what the borrower said, so she can answer.

Whisper through `transformers`. The text goes to lucent/dialog.py and nowhere else: the emotion
model, the readings and the safety latch never see it (tests/test_api.py proves it). It runs once
per finished turn, outside the 500 ms update budget. The model is downloaded once:
    python -m lucent.asr small
"""
import sys

import numpy as np
import torch

from lucent.pipeline import SR

LANGUAGES = ("hi", "en")
MIN_S = 0.3


class Recognizer:
    def __init__(self, size="small", device=None, local_only=True):
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        name = f"openai/whisper-{size}"
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.processor = WhisperProcessor.from_pretrained(name, local_files_only=local_only)
        self.model = WhisperForConditionalGeneration.from_pretrained(name, local_files_only=local_only)
        self.model = self.model.to(self.dev).eval()
        self.name = f"Whisper {size}"

    @torch.no_grad()
    def text(self, audio, lang="hi"):
        """16 kHz mono float32 -> what was said ("" for a clip too short to hold a word)."""
        if len(audio) < MIN_S * SR:
            return ""
        x = self.processor(np.asarray(audio, np.float32), sampling_rate=SR, return_tensors="pt")
        ids = self.model.generate(x.input_features.to(self.dev), language=lang, task="transcribe", max_new_tokens=96)
        return self.processor.batch_decode(ids, skip_special_tokens=True)[0].strip()


def make_recognizer(size, device=None):
    """The recogniser, or None when `size` is "none" or the model has not been downloaded."""
    if size == "none":
        return None
    try:
        return Recognizer(size, device)
    except OSError:
        return None


if __name__ == "__main__":
    Recognizer(sys.argv[1] if len(sys.argv) > 1 else "small", local_only=False)
    print("ready")
