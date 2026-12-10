# Lucent

Voice-only borrower distress detection for debt-collection calls. Team ReBased, Perfios × Techfest IIT Bombay, finals 15–18 Dec 2026.

This page only covers setup and who works where. Everything else is in the 4 docs:

| Doc | What's in it |
|---|---|
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | The whole project in plain English: states, latch rules, training, results (section 14 = runs log) |
| [docs/DATASETS.md](docs/DATASETS.md) | Every dataset, the locked split, licences |
| [docs/JUDGE_QA.md](docs/JUDGE_QA.md) | Answers for judges, sources |
| [PLAN.md](PLAN.md) | Day plan, task checklist, **demo rules (read before playing any audio)**, call scripts |

## 1. Get the code

```powershell
git clone https://github.com/stimpy3/Lucent.git
cd Lucent
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Python 3.11. CPU is enough for running the model and the demo. For training on a GPU, install the CUDA build of torch from pytorch.org first.

## 2. Get the model

The trained model is **not in git**. It is a private repo on Hugging Face: [`lucent-rebased/calls_gru_varied_s42`](https://huggingface.co/lucent-rebased/calls_gru_varied_s42) (v1, current). Its model card has the results and known limits.

1. Log in once on your laptop: `hf auth login` (paste a read token from huggingface.co/settings/tokens).
2. The code downloads it by itself on first use (the model is about 1.2 MB; WavLM, which it listens through, is a few hundred MB from Microsoft).

## 3. Run the model on a recording

From the repo root, on any 16 kHz mono WAV:

```python
import sys; sys.path.insert(0, "scripts")
import soundfile as sf
from huggingface_hub import snapshot_download
from transformers import WavLMModel
from train_calls import load_call_model, predict
from extract_features import wavlm_feats, WAVLM
from lucent.latch import CallGuard

model = load_call_model(snapshot_download("lucent-rebased/calls_gru_varied_s42"), "cpu")
wavlm = WavLMModel.from_pretrained(WAVLM).eval()

audio, sr = sf.read("call.wav", dtype="float32")        # must be 16000 Hz, mono
probs = predict(model, wavlm_feats(wavlm, audio, "cpu"), "stream", "cpu")   # (seconds, 3)

guard = CallGuard()                                      # one per call
for sec, (calm, angry, distressed) in enumerate(probs):
    state, conf = max(zip(("calm", "angry", "distressed"), (calm, angry, distressed)), key=lambda t: t[1])
    d = guard.step({"state": state, "confidence": float(conf)})
    print(sec, state, round(float(conf), 2), d.action.value, d.reason)
```

What comes out:
- The model gives, for each second, how likely the borrower sounds **calm, angry or distressed**. It does not output stressed or resigned: those are rules still to be built (see below).
- `CallGuard` (`lucent/latch.py`) is the safety latch. Every action goes through it. Once it hands off to a human it never reopens. Do not bypass it or add an action that skips it (HOW_IT_WORKS.md sections 5–7).

Run the latch tests with `pytest tests`.

## 3b. Live dashboard (mic or file)

Current engine (chosen 9 Dec, branch `e2v-features-gru`): our GRU on emotion2vec+ large, threshold 0.4.

```powershell
python -I scripts/lucent_demo.py --mic --engine e2v-gru --m 0.4 --tags --pushy-bot
```

- Needs the model folder `models/calls_e2v_s42` (not in git). Get it from the private Hugging Face repo [`lucent-rebased/calls_e2v_s42`](https://huggingface.co/lucent-rebased/calls_e2v_s42) (after `hf auth login`): `python -I -c "from huggingface_hub import snapshot_download; snapshot_download('lucent-rebased/calls_e2v_s42', local_dir='models/calls_e2v_s42')"`. emotion2vec+ large downloads itself (~1.2 GB).
- `--tags` adds the sound tagger (crying, sigh, sneeze...; display only for now). Get it once into `models/efficientat_mn10/`: the weights `mn10_as_mAP_471.pt` from https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1 and the code with `git clone https://github.com/fschmid56/EfficientAT models/efficientat_mn10/code` (MIT licence; we use commit a425fdc).
- `--pushy-bot` pretends the bot script always asks to push for payment, so you can see the action ladder and the latch block it. `--cpu` runs on the laptop CPU (slow: ~0.8 s per update, see PLAN.md handover).
- Older engines: `--engine e2v-large --m 0.013` (emotion2vec+ alone), `--engine v1` (WavLM + GRU; reads live laptop-mic voices as distressed).

Open http://localhost:8765, press **Start**, talk, press **Stop** (the run is saved to `data/runs/`, never committed). `--file call.wav` plays a file instead of the mic.

- `--engine e2v-large` = emotion2vec+ large (downloads itself from Hugging Face, ~1.2 GB). This is the engine that read live voices correctly (HOW_IT_WORKS.md section 14). `--engine v1` = our own WavLM + GRU model; it needs the model folder in `models/calls_gru_varied_s42` and reads live laptop-mic voices as distressed.
- If `pip install -r requirements.txt` pulls in `librosa` and WavLM then fails with "An Application Control policy has blocked this file" (Windows Smart App Control blocks `soxr`), run `pip uninstall -y librosa soxr`. The demo works without them.

## 3c. Call desk (Next.js)

The specialist's screen is in [frontend/](frontend/README.md). It shows scripted calls on its own, plus one live line fed by the dashboard server above (leave that running on port 8765).

```powershell
cd frontend
npm install
npm run dev    # http://localhost:3000
```

## 4. Who works where

The pipeline is split so nobody edits the same files at the same time.

| Area | Owner | Files |
|---|---|---|
| Model training and evaluation, model releases on Hugging Face | Sohan | `scripts/train_*.py`, `scripts/extract_features.py`, `scripts/tune_latch.py`, `lucent/simcalls.py` |
| Safety latch | Shared, change only with tests passing | `lucent/latch.py`, `tests/test_latch.py` |
| Stressed and resigned rules, actions, feedback loop | Team | new files in `lucent/` |
| Collector tone monitor, "haan ji" detection | Team | new files in `lucent/` |
| Live dashboard and demo | Team | new folder, e.g. `app/` |

The task list with dates is in [PLAN.md](PLAN.md) part 1. Tick boxes there as you finish.

When a new model version is released it goes to Hugging Face with a new version line in its model card; the loading code above stays the same. Build against the model's output (3 probabilities per second), not its insides.

## 5. Rules

- Work on your own branch and open a pull request into `main`. Don't push to `main` directly.
- **Never commit data, recordings or model weights** (`data/`, `models/`, `*.wav`, `*.pt` are git-ignored; keep it that way). Several dataset licences forbid sharing.
- **Never play BhavVani, OMG-Emotion, Nonspeech7k or EmoTa clips** in the demo, video or slides. Full list of what may be played: PLAN.md part 2.
- Decisions and results go in the 4 docs above, not new files.
