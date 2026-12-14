"""Live pipeline for one call: audio in, action out (8 Dec).

    borrower audio (16 kHz) -> every 1 s: WavLM on the last 3 s -> features of the newest 1 s
    (10 steps of 0.1 s, layers 4/8/12, as in training) -> call GRU, memory carried across the call
    -> P(calm, angry, distressed) -> distressed scaling factor m -> reading -> CallGuard -> action

Decisions in this file (plain words in docs/ARCHITECTURE.md):
- WavLM sees a 3 s window, not the whole call: 3 s takes ~340 ms on the laptop CPU (measured 8 Dec),
  under the 500 ms budget. Training features came from whole clips (~2-4 s), so 3 s is close.
- Turns: loudness is checked per 0.1 s frame against the call's own noise floor (measured 8 Dec: CREMA-D's
  background sits near -42 dBFS, so a fixed -45 dB cut found no pauses; floor + 6 dB finds about one pause per
  sentence on validation practice calls); a quiet run of 0.5 s or more ends the borrower's turn, and the
  turn's state is the argmax of its averaged, scaled readings (the brief asks for a state per turn).
- Silent seconds (less than 0.2 s of voiced frames: borrower not speaking) are skipped: no reading, the GRU does not advance, the latch
  is not stepped. Without this, silence would read as "poor audio" = unsure, and 2 unsure seconds
  out of 3 would hand off every call. A long silence after a direct question is the separate
  "no_response" red flag (not built yet).
- m (distressed scaling factor) = 0.28 for v1, the operating point picked 8 Dec on validation calls
  (docs/MODEL.md); 0.4 for the e2v-gru engine (calls_e2v_s42, decided 9 Dec, HOW_IT_WORKS section 14),
  its default since 11 Dec so the right m is used without typing --m.
- Only calm / angry / distressed come from the model. Stressed and resigned are rules on top
  (lucent/brief_states.py). They are indicators only (12 Dec): they are shown and change no action.
"""
from __future__ import annotations

import sys
import time
import types
from collections import deque
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.brief_states import BriefStates  # noqa: E402
from lucent.flags import RedFlags, poor_audio  # noqa: E402
from lucent.latch import CallGuard  # noqa: E402
from lucent.policy import ActionLadder  # noqa: E402
from lucent.tagger import SHOW_CUTS  # noqa: E402
from phone_sim import phone_line  # noqa: E402

SR = 16000
UPDATE_S = 1.0          # one reading per second
CONTEXT_S = 3.0         # WavLM window
LAYERS = (4, 8, 12)
POOL = 5                # 5 x 20 ms frames = one 0.1 s step
MODEL_STATES = ("calm", "angry", "distressed")
CRY_CUT = None          # plain tagger crying cut: off. Crying hands off through the cry add-on (lucent/cry_addon.py)
SKIP_SOUNDS = {"sneeze": None, "sniff": None}   # tagger score at which a second is skipped like silence (9 Dec)
CRY_RUN_S = 2           # crying in this many speaking seconds in a row -> red flag (closes the latch)
# A sigh or heavy breathing tips a half-distressed second over (13 Dec). The sound alone does nothing.
# Both numbers are chosen, not measured: we have no labelled distress calls.
SOUND_HELPERS = ("sigh", "breathing")
SOUND_HELP_MIN = 0.35   # distressed (after m) must already be this high
SOUND_MEMORY_S = 3      # speaking seconds a heard sound keeps counting
SILENCE_DBFS = -45.0    # first 3 s of a call: a 0.1 s frame quieter than this is quiet
FLOOR_MARGIN_DB = 6.0   # after that: quiet = within 6 dB of the call's noise floor (its quietest 10% of frames)
MIN_VOICE_DBFS = -55.0  # never counted as voice below this, however quiet the floor (10 Dec, dev page:
#                         after digital silence the floor fell to -95 and -61 dB noise was read as speech)
MIN_SPEECH_S = 0.2      # a second with less voiced time than this is "silent": no reading
TURN_PAUSE_S = 0.5      # a quiet run this long ends the borrower's turn
MODELS = ROOT / "models"
DEFAULT_MODEL = MODELS / "calls_gru_varied_s42"
DEFAULT_M = 0.28
E2V_GRU_M = 0.4      # m for the e2v-gru engine (calls_e2v_s42), chosen 9 Dec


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


def pool_newest(h, n_new):
    """Frames (n, 3, dim) at 50 per s -> 0.1 s steps (steps, 3, dim) for the newest n_new samples."""
    k = min(n_new // (SR // 50), len(h)) // POOL * POOL    # newest frames, whole steps only
    h = h[-k:]
    return h.reshape(k // POOL, POOL, h.shape[1], -1).mean(1)


def stub_librosa():
    """FunASR imports librosa, but we pass arrays. Real librosa pulls in soxr, whose DLL Windows Smart App
    Control blocks, which breaks transformers. So: load transformers first, then register an empty librosa."""
    from transformers import WavLMModel  # noqa: F401
    sys.modules.setdefault("librosa", types.ModuleType("librosa"))


def rounded(x, digits=3):
    """Tensor or array -> nested lists of short floats, for the dev page."""
    x = x.detach().float().cpu().numpy() if torch.is_tensor(x) else np.asarray(x, np.float32)
    return np.round(x.astype(np.float64), digits).tolist()


def spectrum(x, bands=16):
    """Level in dB of 16 bands of 500 Hz, for the dev page."""
    power = np.abs(np.fft.rfft(x))[: len(x) // 2] ** 2
    return [round(float(10 * np.log10(np.mean(b) / len(x) + 1e-9)), 1) for b in np.array_split(power, bands)]


def binned(feats, bins=32):
    """(steps, layers, dim) -> (steps, layers, bins): neighbouring features averaged, to draw as a heat map."""
    return rounded(feats.float().reshape(feats.shape[0], feats.shape[1], bins, -1).mean(-1))


class Detector:
    """Shared, loaded once: WavLM + call GRU. Use `Call` for each call."""

    probe = None            # a dict while the dev page is looking: infer() fills it with what it computed
    encoder = "WavLM base-plus"

    def __init__(self, model_dir=DEFAULT_MODEL, m=DEFAULT_M, device=None):
        from transformers import WavLMModel
        from train_calls import load_call_model
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.wavlm = WavLMModel.from_pretrained("microsoft/wavlm-base-plus").to(self.dev).eval()
        self.gru = load_call_model(model_dir, self.dev).eval()
        if getattr(self.gru, "norm_k", 0):
            raise ValueError("speaker-normalised models are not supported live")
        self.m = float(m)
        self.name = "WavLM + call GRU (v1)"

    @torch.no_grad()
    def features(self, window, n_new):
        """WavLM on the window; returns the steps (n, 3, 768) for its newest n_new samples."""
        hs = self.wavlm(torch.from_numpy(np.ascontiguousarray(window, dtype=np.float32))[None].to(self.dev),
                        output_hidden_states=True).hidden_states
        h = torch.stack([hs[i][0] for i in LAYERS], 1)       # (frames, 3, 768)
        return pool_newest(h, n_new)

    @torch.no_grad()
    def gru_step(self, feats, hidden):
        """Advance the GRU over these steps. Returns P(calm, angry, distressed) and (arousal, valence)
        on the brief's -1..+1 scale (the model's 0..1 output x 2 - 1), both at the last step."""
        g = self.gru
        x = (feats[None].float() * torch.softmax(g.lw, 0)[None, None, :, None]).sum(2)
        z = g.inp(x)
        h, hidden = g.rnn(z, hidden)
        av = torch.sigmoid(g.av(h[0, -1])).cpu().numpy() * 2 - 1
        logits = g.state(h[0, -1])
        if self.probe is not None:
            memory = hidden[0] if isinstance(hidden, tuple) else hidden     # LSTM or GRU
            self.probe.update(features=binned(feats), feature_dim=feats.shape[-1],
                              layer_weights=rounded(torch.softmax(g.lw, 0)), projection=rounded(z[0]),
                              memory=rounded(memory[:, 0]), logits=rounded(logits))
        return torch.softmax(logits, 0).cpu().numpy(), av, hidden

    def infer(self, window, n_new, hidden):
        """One update: P(calm, angry, distressed), (arousal, valence) or None, new memory."""
        t0 = time.perf_counter()
        feats = self.features(window, n_new)
        t1 = time.perf_counter()
        out = self.gru_step(feats, hidden)
        if self.probe is not None:
            self.probe["ms"] = {"encoder": round(1000 * (t1 - t0)), "network": round(1000 * (time.perf_counter() - t1))}
        return out

    def scaled(self, p):
        q = np.asarray(p) * np.array([1.0, 1.0, self.m])
        return q / q.sum()

    def reading(self, p):
        q = self.scaled(p)
        k = int(q.argmax())
        return {"state": MODEL_STATES[k], "confidence": float(q[k]), "audio_ok": True}


E2V_GROUPS = {"calm": ("neutral", "happy"), "angry": ("angry", "disgusted"), "distressed": ("sad", "fearful")}


class E2VDetector(Detector):
    """Engine switch (trial, 8 Dec night): emotion2vec+ (FunASR) in place of WavLM + our GRU.

    Why: our model, trained on acted studio clips, read a calm person on a laptop mic as distressed
    (0.8-0.98) for a whole minute; emotion2vec+ (fine-tuned on ~42.5k hours of pseudo-labelled real
    speech) read the same audio as neutral for ~55 of 63 seconds (docs/MODEL.md).
    It scores the last 3 s window as a whole; no memory between updates, no arousal/valence output.
    Its 9 labels map to our 3 states (E2V_GROUPS); surprised / other / unknown are left out and the
    rest renormalised. m defaults to 1 (no class-weight correction is needed: we did not train it)."""

    def __init__(self, size="base", m=1.0, device=None):
        stub_librosa()
        from funasr import AutoModel
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = AutoModel(model=f"emotion2vec/emotion2vec_plus_{size}", hub="hf", disable_update=True,
                               device=self.dev)
        self.name, self.m = f"emotion2vec+ {size}", float(m)
        self.encoder = self.name
        # Keep three encoder layers' outputs, only to show them on the dev page.
        net = self.model.model
        self.extra = net.modality_encoders["AUDIO"].modality_cfg.num_extra_tokens
        n = len(net.blocks)
        self.grab = {}
        for b in (n // 2 - 1, 3 * n // 4 - 1, n - 1):
            net.blocks[b].register_forward_hook(lambda mod, i, o, b=b: self.grab.__setitem__(b, o[0]))

    def infer(self, window, n_new, hidden):
        t0 = time.perf_counter()
        r = self.model.generate(np.ascontiguousarray(window, dtype=np.float32), granularity="utterance",
                                disable_pbar=True)[0]
        d = {lab.split("/")[-1]: float(sc) for lab, sc in zip(r["labels"], r["scores"])}
        p = np.array([sum(d.get(k, 0.0) for k in E2V_GROUPS[s]) for s in MODEL_STATES])
        if self.probe is not None:
            h = torch.stack([self.grab[b][0, self.extra:] for b in sorted(self.grab)], 1)   # (frames, 3, dim)
            feats = pool_newest(h, n_new)
            self.probe.update(features=binned(feats), feature_dim=feats.shape[-1],
                              labels={k: round(v, 3) for k, v in d.items()},
                              ms={"encoder": round(1000 * (time.perf_counter() - t0))})
        return p / max(p.sum(), 1e-9), None, None


class E2VGruDetector(Detector):
    """Branch e2v-features-gru (9 Dec): our own call GRU, trained on emotion2vec+ large features
    (scripts/extract_e2v.py, LUCENT_FEATS=e2v_large) instead of WavLM. Same steps as v1: every 1 s,
    emotion2vec+ on the last 3 s, the newest 1 s of 0.1 s steps (3 layers x 1024) into the GRU with
    its memory carried. Keeps v1's extras: memory across the call and arousal/valence."""

    def __init__(self, model_dir, m=DEFAULT_M, device=None, memory=True):
        stub_librosa()
        from extract_e2v import E2VFeats
        # memory=False (9 Dec): no memory between updates. Each update reads the whole 3 s window from
        # a fresh start, the way the clip model was trained (one 2-4 s clip at a time), so nothing
        # about time in the call (how long, what came before) can reach the reading.
        self.memory = memory
        self.encoder = "emotion2vec+ large"
        from train_calls import load_call_model
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.fx = E2VFeats(self.dev)
        self.gru = load_call_model(model_dir, self.dev).eval()
        if not getattr(self.gru, "feats", "wavlm").startswith("e2v_large"):
            raise ValueError(f"{model_dir} was not trained on emotion2vec+ features")
        self.m = float(m)
        self.name = f"emotion2vec+ features + our GRU ({Path(model_dir).name}{'' if memory else ', no memory'})"

    def infer(self, window, n_new, hidden):
        if self.memory:
            return super().infer(window, n_new, hidden)
        p, av, _ = self.gru_step(self.features(window, len(window)), None)
        return p, av, None

    @torch.no_grad()
    def features(self, window, n_new):
        return pool_newest(self.fx.frames(window), n_new)       # frames: (n, 3, 1024)


class _Recorder(Detector):
    """A detector that only keeps what the model would have been given."""

    def __init__(self, frames):
        self.frames, self.kept, self.m = frames, [], 1.0

    def infer(self, window, n_new, hidden):
        self.kept.append(pool_newest(self.frames(window), n_new))
        return np.array([1.0, 0.0, 0.0]), None, None


def live_features(frames, x):
    """Training features cut exactly as a live call cuts them, because it is a live call: every second,
    the telephone-line version of the last 3 s goes to `frames` (audio -> (n, layers, dim) at 50 per s)
    and the newest second's 0.1 s steps are kept; silent seconds are skipped. Returns (steps, layers,
    dim) as a numpy array, or None if nothing in the clip counts as speech."""
    rec = _Recorder(frames)
    x = np.concatenate([x, np.zeros((-len(x)) % SR, np.float32)])
    Call(rec).feed(x)
    return torch.cat(rec.kept).cpu().numpy() if rec.kept else None


def _tags(tagger, sc):
    t = {k: float(f"{v:.4g}") for k, v in sc.items()}
    t["heard"] = tagger.heard(sc)
    return t


class Call:
    """One call. feed() audio as it arrives; it returns one record per new second of audio.

    Record: t (s), speech, and when speaking: p (raw P calm/angry/distressed), arousal, valence (-1..+1),
    reading (what the latch got), action, allowed (actions the UI may offer), latched, reason, ms.
    A turn = a run of speaking seconds; when it ends (a silent second, or finish()), the record also
    carries turn = {start, end, state, confidence}: the state from the turn's averaged, scaled readings."""

    def __init__(self, det: Detector, tagger=None, trace=False, vulnerable=False, phone=True, cry=None, warmup=0):
        self.det = det
        self.warmup, self.spoken = warmup, 0   # the first `warmup` spoken seconds are read but act on nothing
        self.phone = phone          # the model hears a telephone line, as in training
        self.trace = trace          # dev page: each record also carries every stage's inputs and outputs
        self.tagger = tagger        # lucent/tagger.py SoundTagger or None (9 Dec): crying red flag + sound tags
        self.cry = cry              # lucent/cry_addon.py CryAddon or None (11 Dec): adult crying -> red flag
        if cry is not None and (tagger is None or not hasattr(det, "fx")):
            raise ValueError("the crying add-on needs the sound tagger and an emotion2vec+ engine")
        self.cry_run = 0            # speaking seconds in a row with crying (CRY_CUT or the add-on)
        self.sounds = deque(maxlen=SOUND_MEMORY_S)   # sigh / breathing heard in the last speaking seconds
        self.guard = CallGuard(vulnerable)
        self.audio = np.zeros(0, np.float32)
        self.done = 0               # samples already turned into readings
        self.hidden = None
        self.t = 0.0
        self.turn = []              # (t, raw p) of the current turn
        self.turns = []
        self.frames_db = deque(maxlen=600)   # loudness of the last 60 s of 0.1 s frames (noise floor)
        self.brief = BriefStates()   # the brief's 5 states: stressed and resigned are rules on top
        self.flags = RedFlags()       # no answer to a question, sudden calm after anger
        self.ladder = ActionLadder()  # proposes slow down / offer restructuring; the guard decides (9 Dec)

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
        if pause or not rec["speech"]:      # the borrower paused or stopped: the turn ends here
            tr = self._close_turn()
            if tr:
                rec["turn"] = tr
        if trace is not None:
            trace["turn_so_far"] = [MODEL_STATES[int(self.det.scaled(p).argmax())] for _, p in self.turn]
            # read only: the guard's own memory, to show why it decided
            trace["latch"] = {"recent_bad": list(self.guard._recent), "calm_run": self.guard._calm_run,
                              "latched": self.guard.latched, "reason": self.guard.reason}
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

        r = self.det.reading(p)
        r = self._sound_help(rec, r, p, tags)
        flag = self.flags.speech(r["state"], speech_db)
        if self._crying(tags, crying):
            flag = "crying"
        if flag:
            r = dict(r, red_flag=flag)

        ar, va = (None, None) if av is None else (round(float(av[0]), 3), round(float(av[1]), 3))
        brief = self.brief.step(r["state"], ar, va, speech_db)
        # brief (stressed, resigned) is shown only (12 Dec): the latch and ladder hear the model.
        self.turn.append((self.t, p))
        self.spoken += 1
        if self.spoken <= self.warmup and flag != "crying":     # crying still acts at once
            rec.update(p=[round(float(x), 3) for x in p], tags=tags, arousal=ar, valence=va, reading=r, brief=brief,
                       warming=True, action=None, latched=self.guard.latched, reason=self.guard.reason)
            return p
        proposal, why = self.ladder.step(r["state"], requested)
        d = self.guard.step(r, proposal)
        rec.update(p=[round(float(x), 3) for x in p], tags=tags, arousal=ar, valence=va, reading=r, brief=brief,
                   # getattr: an unknown requested string passes through; the guard ignores it
                   ladder={"level": self.ladder.level, "proposed": getattr(proposal, "value", proposal), "why": why},
                   action=d.action.value, allowed=sorted(a.value for a in d.allowed), latched=d.latched,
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
        self._skip(rec, self.guard.step(reading))

    def _silent(self, rec):
        """No speech. The latch is stepped only if the silence itself is a red flag."""
        flag = self.flags.silence()
        decision = None
        if flag:
            rec["red_flag"] = flag
            decision = self.guard.step({"state": None, "red_flag": flag})
        self._skip(rec, decision)

    def _skip(self, rec, decision):
        """Fills in a record with no reading. `allowed` is set when the latch had something to say."""
        rec.update(action=None, latched=self.guard.latched)
        if decision is not None:
            rec["allowed"] = sorted(a.value for a in decision.allowed)
        if self.guard.latched:
            rec["reason"] = self.guard.reason


def make_cry_addon(det, tagger):
    """The crying add-on (lucent/cry_addon.py) when its model is in models/cry_addon/ and the engine has
    emotion2vec+ features and a tagger, else None (crying is then shown only)."""
    from lucent.cry_addon import load_default
    return load_default() if tagger is not None and hasattr(det, "fx") else None


def make_tagger(device=None):
    """The sound tagger when its weights are in models/, else None (the crying red flag is then off)."""
    from lucent.tagger import WEIGHTS, SoundTagger
    return SoundTagger(device=device) if WEIGHTS.exists() else None


def make_detector(engine, model="calls_e2v_s42", device=None):
    """The detector behind each --engine name (demo server and practice-call run)."""
    if engine == "v1":
        return Detector(device=device)
    if engine == "e2v-gru":
        return E2VGruDetector(MODELS / model, m=E2V_GRU_M, device=device)
    if engine == "e2v-clip":    # no memory: clip model on each 3 s window (9 Dec)
        return E2VGruDetector(MODELS / "gru_e2v_s42", device=device, memory=False)
    return E2VDetector(engine.split("-")[1], device=device)
