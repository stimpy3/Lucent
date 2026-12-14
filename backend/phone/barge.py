"""Hearing the caller start to talk over Ava."""
import audioop
from collections import deque


class Interruption:
    """True once the caller has been loud for `frames` 20 ms frames in a row. A cough or a click is not enough; a word is.

    `rms` is the level until the caller has been heard. Then it is a third of their usual speaking level, never below
    half of `rms` or above three times it, as on the screens (frontend/src/lib/dev/mic.ts). Not tuned."""

    def __init__(self, rms=900, frames=15):       # 15 frames = 0.3 s, as on the screens
        self.base = self.rms = rms
        self.frames, self.run = frames, 0
        self.heard = deque(maxlen=1500)         # levels of the last 30 s of the caller's sound

    def learn(self, frame):
        """A frame from while the caller is being listened to."""
        level = audioop.rms(frame, 2)
        if level >= self.base / 2:
            self.heard.append(level)

    def hear(self, frame):
        """One 16-bit frame. Returns True when this is an interruption."""
        self.run = self.run + 1 if audioop.rms(frame, 2) >= self.rms else 0
        return self.run >= self.frames

    def reset(self):
        """Before each of Ava's lines: start counting again, at the level of the voice heard so far."""
        self.run = 0
        if len(self.heard) >= 50:               # one second
            usual = sorted(self.heard)[3 * (len(self.heard) - 1) // 4]
            self.rms = min(max(usual / 3, self.base / 2), self.base * 3)
