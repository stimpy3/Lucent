"""Live pipeline for one call: audio in, action out (8 Dec).

    borrower audio (16 kHz) -> every 1 s: WavLM on the last 3 s -> features of the newest 1 s
    (10 steps of 0.1 s, layers 4/8/12, as in training) -> call GRU, memory carried across the call
    -> P(calm, angry, distressed) -> distressed scaling factor m -> reading -> CallGuard -> action

Decisions in this file (plain words in docs/HOW_IT_WORKS.md section 3):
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
  (HOW_IT_WORKS.md section 14, "Operating point"). Not final until frozen.
- Only calm / angry / distressed come from the model. Stressed and resigned are rules on top (not built yet).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from lucent.latch import CallGuard  # noqa: E402

SR = 16000
UPDATE_S = 1.0          # one reading per second
CONTEXT_S = 3.0         # WavLM window
LAYERS = (4, 8, 12)
POOL = 5                # 5 x 20 ms frames = one 0.1 s step
MODEL_STATES = ("calm", "angry", "distressed")
CRY_CUT = None          # tagger crying score that counts; None = tags shown only (set from validation, 9 Dec)
SKIP_SOUNDS = {"sneeze": None, "sniff": None}   # tagger score at which a second is skipped like silence (9 Dec)
CRY_RUN_S = 2           # crying in this many speaking seconds in a row -> red flag (closes the latch)
SILENCE_DBFS = -45.0    # first 3 s of a call: a 0.1 s frame quieter than this is quiet
FLOOR_MARGIN_DB = 6.0   # after that: quiet = within 6 dB of the call's noise floor (its quietest 10% of frames)
MIN_SPEECH_S = 0.2      # a second with less voiced time than this is "silent": no reading
TURN_PAUSE_S = 0.5      # a quiet run this long ends the borrower's turn
DEFAULT_MODEL = ROOT / "models" / "calls_gru_varied_s42"
DEFAULT_M = 0.28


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


from lucent.brief_states import BriefStates  # noqa: E402
from lucent.policy import ActionLadder  # noqa: E402


class Detector:
    """Shared, loaded once: WavLM + call GRU. Use `Call` for each call."""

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
        h = torch.stack([hs[i][0] for i in LAYERS], 1)       # (frames, 3, 768), 50 frames per s
        k = min(n_new // (SR // 50), len(h)) // POOL * POOL    # newest frames, whole steps only
        h = h[-k:]
        return h.reshape(k // POOL, POOL, len(LAYERS), -1).mean(1)

    @torch.no_grad()
    def gru_step(self, feats, hidden):
        """Advance the GRU over these steps. Returns P(calm, angry, distressed) and (arousal, valence)
        on the brief's -1..+1 scale (the model's 0..1 output x 2 - 1), both at the last step."""
        g = self.gru
        x = (feats[None].float() * torch.softmax(g.lw, 0)[None, None, :, None]).sum(2)
        h, hidden = g.rnn(g.inp(x), hidden)
        av = torch.sigmoid(g.av(h[0, -1])).cpu().numpy() * 2 - 1
        return torch.softmax(g.state(h[0, -1]), 0).cpu().numpy(), av, hidden

    def infer(self, window, n_new, hidden):
        """One update: P(calm, angry, distressed), (arousal, valence) or None, new memory."""
        return self.gru_step(self.features(window, n_new), hidden)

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
    speech) read the same audio as neutral for ~55 of 63 seconds (HOW_IT_WORKS.md section 14).
    It scores the last 3 s window as a whole; no memory between updates, no arousal/valence output.
    Its 9 labels map to our 3 states (E2V_GROUPS); surprised / other / unknown are left out and the
    rest renormalised. m defaults to 1 (no class-weight correction is needed: we did not train it)."""

    def __init__(self, size="base", m=1.0, device=None):
        import types
        from transformers import WavLMModel  # noqa: F401  (load transformers before the librosa stub)
        sys.modules.setdefault("librosa", types.ModuleType("librosa"))  # FunASR imports librosa; we pass arrays.
        # Real librosa pulls in soxr, whose DLL Windows Smart App Control blocks, which breaks transformers.
        from funasr import AutoModel
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = AutoModel(model=f"emotion2vec/emotion2vec_plus_{size}", hub="hf", disable_update=True,
                               device=self.dev)
        self.name, self.m = f"emotion2vec+ {size}", float(m)

    def infer(self, window, n_new, hidden):
        r = self.model.generate(np.ascontiguousarray(window, dtype=np.float32), granularity="utterance",
                                disable_pbar=True)[0]
        d = {lab.split("/")[-1]: float(sc) for lab, sc in zip(r["labels"], r["scores"])}
        p = np.array([sum(d.get(k, 0.0) for k in E2V_GROUPS[s]) for s in MODEL_STATES])
        return p / max(p.sum(), 1e-9), None, None


class E2VGruDetector(Detector):
    """Branch e2v-features-gru (9 Dec): our own call GRU, trained on emotion2vec+ large features
    (scripts/extract_e2v.py, LUCENT_FEATS=e2v_large) instead of WavLM. Same steps as v1: every 1 s,
    emotion2vec+ on the last 3 s, the newest 1 s of 0.1 s steps (3 layers x 1024) into the GRU with
    its memory carried. Keeps v1's extras: memory across the call and arousal/valence."""

    def __init__(self, model_dir, m=DEFAULT_M, device=None, memory=True):
        import types
        from transformers import WavLMModel  # noqa: F401  (before the librosa stub)
        sys.modules.setdefault("librosa", types.ModuleType("librosa"))
        from extract_e2v import E2VFeats
        # memory=False (9 Dec): no memory between updates. Each update reads the whole 3 s window from
        # a fresh start, the way the clip model was trained (one 2-4 s clip at a time), so nothing
        # about time in the call (how long, what came before) can reach the reading.
        self.memory = memory
        from train_calls import load_call_model
        self.dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.fx = E2VFeats(self.dev)
        self.gru = load_call_model(model_dir, self.dev).eval()
        if getattr(self.gru, "feats", "wavlm") != "e2v_large":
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
        h = self.fx.frames(window)                              # (frames at 50 Hz, 3, 1024)
        k = min(n_new // (SR // 50), len(h)) // POOL * POOL
        h = h[-k:]
        return h.reshape(k // POOL, POOL, h.shape[1], -1).mean(1)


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

    def __init__(self, det: Detector, tagger=None):
        self.det = det
        self.tagger = tagger        # lucent/tagger.py SoundTagger or None (9 Dec): crying red flag + sound tags
        self.cry_run = 0            # speaking seconds in a row with crying above CRY_CUT
        self.guard = CallGuard()
        self.audio = np.zeros(0, np.float32)
        self.done = 0               # samples already turned into readings
        self.hidden = None
        self.t = 0.0
        self.turn = []              # (t, raw p) of the current turn
        self.turns = []
        self.frames_db = []         # loudness of recent 0.1 s frames (noise floor estimate)
        self.brief = BriefStates()   # the brief's 5 states (rules on top; display only, 9 Dec)
        self.ladder = ActionLadder()  # proposes slow down / offer restructuring; the guard decides (9 Dec)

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
            fdb = frame_db(new)
            self.frames_db = (self.frames_db + list(fdb))[-600:]          # last 60 s
            thr = (np.percentile(self.frames_db, 10) + FLOOR_MARGIN_DB) if len(self.frames_db) >= 30                 else SILENCE_DBFS
            v = fdb > thr
            rec = {"t": self.t, "speech": bool(v.sum() / 10 >= MIN_SPEECH_S)}
            pause = longest_quiet(v) >= TURN_PAUSE_S
            sc, t0 = None, time.perf_counter()
            if rec["speech"] and self.tagger is not None:   # tagger first: it may say "skip this second"
                sc = self.tagger.scores(self.audio[max(0, self.done - int(CONTEXT_S * SR)):self.done])
                crying = CRY_CUT is not None and sc["crying"] >= CRY_CUT       # crying is never skipped
                hit = [] if crying else [k for k, c in SKIP_SOUNDS.items() if c is not None and sc[k] >= c]
                if hit:    # a sneeze/sniff, not speech: handled exactly like a silent second (no reading)
                    rec.update(speech=False, skipped=hit[0], tags=_tags(self.tagger, sc),
                               ms=round(1000 * (time.perf_counter() - t0)))
            if rec["speech"]:
                lo = max(0, self.done - int(CONTEXT_S * SR))
                p, av, self.hidden = self.det.infer(self.audio[lo:self.done], step, self.hidden)
                r = self.det.reading(p)
                tags = None
                if sc is not None:
                    tags = _tags(self.tagger, sc)
                    self.cry_run = self.cry_run + 1 if CRY_CUT is not None and sc["crying"] >= CRY_CUT else 0
                    if self.cry_run >= CRY_RUN_S:
                        r = dict(r, red_flag="crying")
                ar, va = (None, None) if av is None else (round(float(av[0]), 3), round(float(av[1]), 3))
                brief = self.brief.step(r["state"], ar, va, float(fdb[v].mean()))
                proposal, why = self.ladder.step(brief["state"], requested)
                d = self.guard.step(r, proposal)
                self.turn.append((self.t, p))
                rec.update(p=[round(float(x), 3) for x in p], tags=tags, arousal=ar, valence=va, reading=r, brief=brief,
                           # getattr: an unknown requested string passes through; the guard ignores it
                           ladder={"level": self.ladder.level, "proposed": getattr(proposal, "value", proposal),
                                   "why": why},
                           action=d.action.value, allowed=sorted(a.value for a in d.allowed), latched=d.latched,
                           reason=d.reason, ms=round(1000 * (time.perf_counter() - t0)))
                if pause:  # the borrower paused inside this second: the turn ends here
                    tr = self._close_turn()
                    if tr:
                        rec["turn"] = tr
            else:
                rec.update(action=None, latched=self.guard.latched)
                tr = self._close_turn()
                if tr:
                    rec["turn"] = tr
            out.append(rec)
            # keep memory bounded: only the last CONTEXT_S of audio is ever needed
            cut = max(0, self.done - int(CONTEXT_S * SR))
            if cut:
                self.audio, self.done = self.audio[cut:], self.done - cut
        return out
