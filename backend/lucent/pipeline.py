"""Live pipeline for one call: audio in, action out.

    borrower audio (16 kHz) -> every 1 s: the emotion model on the last 3 s (lucent/model.py)
    -> reading -> stressed and resigned rules -> the matrix (ladder, latch, tone) -> action and tone

Decisions in this file (plain words in docs/ARCHITECTURE.md):
- Turns: loudness is checked per 0.1 s frame against the call's own noise floor; a quiet run of 0.5 s or
  more ends the borrower's turn, and the turn's state is the argmax of its averaged, scaled readings.
- Silent seconds (less than 0.2 s of voiced frames) are skipped: no reading, the GRU does not advance and
  the latch is not stepped. Otherwise silence would read as unsure and hand off every call.
- Only calm / angry / distressed come from the model. Stressed and resigned are rules on top
  (lucent/brief_states.py). Either one blocks pressure; neither locks the call.
"""
from __future__ import annotations

import time
from collections import deque

import numpy as np

from lucent.brief_states import BriefStates
from lucent.flags import RedFlags, poor_audio
from lucent.matrix import Matrix
from lucent.model import MODEL_STATES, SR, Detector, phone_line, rounded
from lucent.tagger import SHOW_CUTS

UPDATE_S = 1.0          # one reading per second
CONTEXT_S = 3.0         # what the model sees each time
CRY_CUT = None          # tagger crying score that counts; None = tags shown only (still being tested)
SKIP_SOUNDS = {"sneeze": None, "sniff": None}   # tagger score at which a second is skipped like silence (9 Dec)
CRY_RUN_S = 2           # crying in this many speaking seconds in a row -> red flag (closes the latch)
SILENCE_DBFS = -45.0    # first 3 s of a call: a 0.1 s frame quieter than this is quiet
FLOOR_MARGIN_DB = 6.0   # after that: quiet = within 6 dB of the call's noise floor (its quietest 10% of frames)
MIN_VOICE_DBFS = -55.0  # never counted as voice below this, however quiet the floor (10 Dec, dev page:
#                         after digital silence the floor fell to -95 and -61 dB noise was read as speech)
SOUND_HELPERS = ("sigh", "breathing")
SOUND_HELP_MIN = 0.35   # distressed (after m) must already be this high for a sigh or breathing to count
SOUND_MEMORY_S = 3      # speaking seconds a heard sound keeps counting
MIN_SPEECH_S = 0.2      # a second with less voiced time than this is "silent": no reading
TURN_PAUSE_S = 0.5      # a quiet run this long ends the borrower's turn
CUT_WINDOW_S = 3        # after the agent is cut off, this many seconds ...
CUT_SPEECH_S = 1.0      # ... must hold this much speech for it to count as talking over (a cough does not)


def dbfs(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def frame_db(x):
    n = SR // 10
    return np.array([dbfs(x[i:i + n]) for i in range(0, len(x) - n + 1, n)])


def longest_quiet(v):
    best = run = 0
    for f in v:
        run = 0 if f else run + 1
        best = max(best, run)
    return best / 10


def spectrum(x, bands=16):
    """Level in dB of 16 bands of 500 Hz, for the dev page."""
    power = np.abs(np.fft.rfft(x))[: len(x) // 2] ** 2
    return [round(float(10 * np.log10(np.mean(b) / len(x) + 1e-9)), 1) for b in np.array_split(power, bands)]


def _tags(tagger, sc):
    t = {k: float(f"{v:.4g}") for k, v in sc.items()}
    t["heard"] = tagger.heard(sc)
    return t


class Call:
    """One call. feed() audio as it arrives; it returns one record per new second of audio.

    Record: t (s), speech, and when speaking: p (raw P calm/angry/distressed), scores (all five states,
    0 to 1: the model's three as the latch weighs them, and the two rules' strengths), arousal, valence (-1..+1),
    reading (what the latch got), action, tone (id, tone, speed; None once locked), allowed (actions the UI may offer), latched, reason, ms.
    A turn = a run of speaking seconds; when it ends (a silent second, or finish()), the record also
    carries turn = {start, end, state, confidence}: the state from the turn's averaged, scaled readings."""

    def __init__(self, det: Detector, tagger=None, trace=False, vulnerable=False, cry=None, profile=None,
                 warmup=0, phone=True, notice_first=False):
        self.det = det
        self.warmup, self.spoken = warmup, 0   # the first `warmup` spoken seconds cannot lock or open pressure
        self.phone = phone          # the model hears a telephone line, as in training
        self.sounds = deque(maxlen=SOUND_MEMORY_S)   # sigh / breathing heard in the last speaking seconds
        self.trace = trace          # dev page: each record also carries every stage's inputs and outputs
        self.tagger = tagger        # lucent/tagger.py SoundTagger or None (9 Dec): crying red flag + sound tags
        self.cry = cry              # lucent/cry_addon.py CryAddon or None (11 Dec): adult crying -> red flag
        if cry is not None and (tagger is None or not hasattr(det, "fx")):
            raise ValueError("the crying add-on needs the sound tagger and an emotion2vec+ engine")
        self.cry_run = 0            # speaking seconds in a row with crying (CRY_CUT or the add-on)
        self.matrix = Matrix(profile, vulnerable, notice_first)    # proposes, decides and picks the tone
        self.guard = self.matrix.guard
        self.audio = np.zeros(0, np.float32)
        self.done = 0               # samples already turned into readings
        self.hidden = None
        self.t = 0.0
        self.turn = []              # (t, raw p) of the current turn
        self.turns = []
        self.frames_db = deque(maxlen=600)   # loudness of the last 60 s of 0.1 s frames (noise floor)
        self.brief = BriefStates()   # the brief's 5 states: stressed and resigned are rules on top
        self.flags = RedFlags()       # no answer to a question, sudden calm after anger
        self.cut = None               # [seconds left, speech heard, when] after the agent was cut off

    def asked(self):
        """The agent just asked something: a long silence from here is a red flag."""
        self.flags.asked()

    def _close_turn(self):
        if not self.turn:
            return None
        q = self.det.scaled(np.mean([p for _, p in self.turn], 0))
        k = int(q.argmax())
        tr = {"start": self.turn[0][0] - UPDATE_S, "end": self.turn[-1][0], "state": MODEL_STATES[k],
              "confidence": round(float(q[k]), 3)}
        self.turns.append(tr)
        self.turn = []
        return tr

    def interrupted(self, at):
        """The agent was cut off `at` seconds into the call. Counted only if speech follows (_count_cut)."""
        self.cut = [CUT_WINDOW_S, 0.0, at]

    def _count_cut(self, rec, speech_s):
        left, heard, at = self.cut
        heard += speech_s
        if heard >= CUT_SPEECH_S:
            rec["talk_over"] = self.matrix.talked_over(at)
        self.cut = None if heard >= CUT_SPEECH_S or left <= 1 else [left - 1, heard, at]

    def finish(self):
        """Call ended: close the last turn. Returns it (or None)."""
        return self._close_turn()

    def feed(self, chunk, requested=None):
        self.audio = np.concatenate([self.audio, np.asarray(chunk, np.float32)])
        step = int(UPDATE_S * SR)
        out = []
        while len(self.audio) - self.done >= step:
            new = self.audio[self.done:self.done + step]
            self.done += step
            self.t += UPDATE_S
            out.append(self._second(new, requested))
            # keep memory bounded: only the last CONTEXT_S of audio is ever needed
            cut = max(0, self.done - int(CONTEXT_S * SR))
            if cut:
                self.audio, self.done = self.audio[cut:], self.done - cut
        return out

    def _window(self):
        """The audio the model and the tagger see: the last CONTEXT_S up to now."""
        return self.audio[max(0, self.done - int(CONTEXT_S * SR)):self.done]

    def _threshold(self, frames):
        """Loudness a frame must pass to count as voice, from this call's noise floor."""
        self.frames_db.extend(frames)
        if len(self.frames_db) < 30:
            return SILENCE_DBFS
        return max(np.percentile(self.frames_db, 10) + FLOOR_MARGIN_DB, MIN_VOICE_DBFS)

    def _second(self, new, requested):
        """One new second of audio -> its record."""
        fdb = frame_db(new)
        thr = self._threshold(fdb)
        voiced = fdb > thr
        rec = {"t": self.t, "speech": bool(voiced.sum() / 10 >= MIN_SPEECH_S)}
        pause = longest_quiet(voiced) >= TURN_PAUSE_S
        t0 = time.perf_counter()
        trace = None
        if self.trace:
            trace = rec["trace"] = {
                "window_s": round(min(self.done, int(CONTEXT_S * SR)) / SR, 1),
                "frames_db": rounded(fdb, 1), "threshold_db": round(float(thr), 1),
                "voiced": voiced.tolist(), "voiced_s": round(float(voiced.sum()) / 10, 1), "pause": bool(pause),
                "level_db": round(float(dbfs(new)), 1), "peak": round(float(np.abs(new).max()), 3)}
        tags, crying = None, False
        if rec["speech"] and self.tagger is not None:   # tagger first: it may say "skip this second"
            tags, crying = self._tag(rec, t0)
        problem = poor_audio(new) if rec["speech"] else None
        if self.cut:        # before the matrix hears this second, so that it already counts
            self._count_cut(rec, float(voiced.sum()) / 10 if rec["speech"] and not problem else 0.0)
        if problem:         # skipped like silence: the model is not asked about audio it cannot trust
            self._unusable(rec, problem, tags, crying)
            rec["ms"] = round(1000 * (time.perf_counter() - t0))
        elif rec["speech"]:
            p = self._hear(rec, new, float(fdb[voiced].mean()), tags, crying, requested, trace)
            rec["ms"] = round(1000 * (time.perf_counter() - t0))
            if trace is not None:
                trace.update(p_scaled=rounded(self.det.scaled(p)), m=self.det.m)
        else:
            self._silent(rec)
        rec["tone"] = self.matrix.spoken and self.matrix.spoken.short
        if self.matrix.easing:
            rec["easing"] = True
        if self.guard.notice:
            rec["notice"] = True
        if pause or not rec["speech"]:      # the borrower paused or stopped: the turn ends here
            tr = self._close_turn()
            if tr:
                rec["turn"] = tr
        if trace is not None:
            trace["turn_so_far"] = [MODEL_STATES[int(self.det.scaled(p).argmax())] for _, p in self.turn]
            # read only: the guard's own memory, to show why it decided
            trace["latch"] = {"recent_bad": list(self.guard._recent), "calm_run": self.guard._calm_run,
                              "distress_heard": self.guard.distress_heard, "notice": self.guard.notice, "latched": self.guard.latched, "reason": self.matrix.reason}
        return rec

    def _tag(self, rec, t0):
        """Sound tagger on this second. A sneeze or sniff turns the record into a silent one."""
        sc = self.tagger.scores(self._window())
        tags = _tags(self.tagger, sc)
        crying = CRY_CUT is not None and sc["crying"] >= CRY_CUT       # crying is never skipped
        if self.cry is not None:   # same unfiltered 3 s window as the tagger, as in its training and test
            e = self.det.fx.frames(self._window()).mean(0).reshape(-1).float().cpu().numpy()
            tags["cry_adult"] = round(self.cry.p_adult(self.tagger.last_all, e), 4)
            crying = crying or tags["cry_adult"] > self.cry.cut
        hit = [] if crying else [k for k, c in SKIP_SOUNDS.items() if c is not None and sc[k] >= c]
        if hit:    # not speech: handled exactly like a silent second (no reading)
            rec.update(speech=False, skipped=hit[0], tags=tags, ms=round(1000 * (time.perf_counter() - t0)))
        return tags, crying

    def _hear(self, rec, new, speech_db, tags, crying, requested, trace):
        """A speaking second: model -> reading -> rules -> latch. Fills `rec`, returns p."""
        window = self._window()
        if self.phone:
            window = phone_line(window)
        if trace is not None:
            trace.update(spectrum_in=spectrum(new), spectrum_model=spectrum(window[-len(new):]))
        self.det.probe = trace      # the detector adds its own stages to the trace
        try:
            p, av, self.hidden = self.det.infer(window, len(new), self.hidden)
        finally:
            self.det.probe = None

        r = self._sound_help(rec, self.det.reading(p), p, tags)
        flag = self.flags.speech(r["state"], speech_db)
        if self._crying(tags, crying):
            flag = "crying"
        if flag:
            r = dict(r, red_flag=flag)

        ar, va = (None, None) if av is None else (round(float(av[0]), 3), round(float(av[1]), 3))
        brief = self.brief.step(r["state"], ar, va, speech_db)
        if brief["state"] != r["state"]:     # a rule state: the latch must hear it too
            r = dict(r, state=brief["state"])
        self.spoken += 1
        if self.spoken <= self.warmup and flag != "crying":     # their first seconds are often misread
            self.guard.note(r)                  # it cannot lock the call, but distress is not forgotten
            self.turn.append((self.t, p))
            rec.update(p=[round(float(x), 3) for x in p], tags=tags, arousal=ar, valence=va, reading=r, brief=brief,
                       warming=True, action=None, latched=self.guard.latched, reason=self.matrix.reason)
            return p
        d, ladder = self.matrix.hear(r, requested)
        self.turn.append((self.t, p))
        scores = {**dict(zip(MODEL_STATES, rounded(self.det.scaled(p)))), **self.brief.strengths()}
        rec.update(p=[round(float(x), 3) for x in p], scores=scores, tags=tags, arousal=ar, valence=va, reading=r, brief=brief,
                   ladder=ladder, action=d.action.value, allowed=sorted(a.value for a in d.allowed), latched=d.latched,
                   reason=d.reason)
        return p

    def _sound_help(self, rec, r, p, tags):
        """A sigh or heavy breathing nearby + distress already raised -> this second reads distressed."""
        if tags is None:
            return r
        self.sounds.append(next((k for k in SOUND_HELPERS if tags.get(k, 0) >= SHOW_CUTS[k]), None))
        near = next((s for s in reversed(self.sounds) if s), None)
        if near:
            rec["sound_near"] = near
        q = float(self.det.scaled(p)[MODEL_STATES.index("distressed")])
        if not near or r["state"] == "distressed" or q < SOUND_HELP_MIN:
            return r
        rec["sound_helped"] = near
        return dict(r, state="distressed", confidence=q)

    def _crying(self, tags, crying):
        """Counts crying seconds in a row. True when there are enough for the red flag."""
        if tags is None:
            return False
        self.cry_run = self.cry_run + 1 if crying else 0
        return self.cry_run >= CRY_RUN_S

    def _unusable(self, rec, problem, tags, crying):
        """Speech on audio that cannot be trusted: no reading and no turn, but the latch is told, so it
        allows no pressure meanwhile and hands off if this goes on."""
        reading = {"state": None, "audio_ok": False}
        if self._crying(tags, crying):
            reading["red_flag"] = "crying"
        rec.update(speech=False, skipped="poor audio", audio_problem=problem)
        self._skip(rec, self.matrix.skip(reading))

    def _silent(self, rec):
        """No speech. The latch is stepped only if the silence itself is a red flag."""
        flag = self.flags.silence()
        decision = None
        if flag:
            rec["red_flag"] = flag
            decision = self.matrix.skip({"state": None, "red_flag": flag})
        self._skip(rec, decision)

    def _skip(self, rec, decision):
        """Fills in a record with no reading. `allowed` is set when the latch had something to say."""
        rec.update(action=None, latched=self.guard.latched)
        if decision is not None:
            rec["allowed"] = sorted(a.value for a in decision.allowed)
        if self.guard.latched:
            rec["reason"] = self.matrix.reason


def make_cry_addon(det, tagger):
    """The crying add-on (lucent/cry_addon.py) when its model is in models/cry_addon/ and the engine has
    emotion2vec+ features and a tagger, else None (crying is then shown only)."""
    from lucent.cry_addon import load_default
    return load_default() if tagger is not None and hasattr(det, "fx") else None


def make_tagger(device=None):
    """The sound tagger when its weights are in models/, else None (the crying red flag is then off)."""
    from lucent.tagger import WEIGHTS, SoundTagger
    return SoundTagger(device=device) if WEIGHTS.exists() else None
