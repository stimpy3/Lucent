"""Hearing the caller start to talk over Ava."""
import audioop


class Interruption:
    """True once the caller has been loud for `frames` 20 ms frames in a row. A cough or a click is not enough; a word is."""

    def __init__(self, rms=900, frames=15):       # 15 frames = 0.3 s, as on the screens
        self.rms, self.frames, self.run = rms, frames, 0

    def hear(self, frame):
        """One 16-bit frame. Returns True when this is an interruption."""
        self.run = self.run + 1 if audioop.rms(frame, 2) >= self.rms else 0
        return self.run >= self.frames

    def reset(self):
        self.run = 0
