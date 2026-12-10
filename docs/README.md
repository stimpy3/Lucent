# Lucent

Voice-only borrower distress detection for debt-collection calls. Lucent listens to how the borrower sounds, not what they say. Once it hears distress, pressure is locked out in code and the call goes to a person.

Team ReBased, Perfios × Techfest IIT Bombay, Problem 1. Finals 15–18 Dec 2026.

**New here?** Read this page, then [FEATURES.md](FEATURES.md): every screen, every widget, every term. `dev/soumil` is the latest and most complete version of the product.

## What this branch adds since `main`

`main` has the first backend only: the v1 model (WavLM + GRU), the safety latch and the demo server's own web page. Everything below is on `dev/soumil`.

**Model and rules** (9 Dec, from the `e2v-features-gru` branch)

- Our own GRU trained on emotion2vec+ features (`--engine e2v-gru`), with far fewer false handoffs than v1 ([MODEL.md](MODEL.md)).
- Action ladder (slow down, then offer restructuring), the five states with stressed and resigned as rules, and a sound tagger.
- Training and evaluation scripts, saved results and the training report.

**Call desk** (9–10 Dec, new, `frontend/`)

- Next.js app with four screens: Home, Live console, Promises, Borrower.
- Scripted calls that run through a copy of the safety latch, and one live line fed by the backend.
- Handoff pop-up, join and hand back, suggested lines, promise recording, collector tone demo, matched-pair view, ethics note.

**Restructure** (10 Dec)

- Code is split into `backend/`, `frontend/` and `docs/`. All written material is in `docs/`.
- The old support-desk frontend and scattered notes were removed.

**Safety and input** (10 Dec)

- A borrower marked vulnerable can never get a pressure action.
- Resigned now locks the live call; stressed blocks pressure.
- Clipped or dropping audio counts as unsure, so it fails towards a person.
- Two new red flags: no answer to a question, and sudden calm after anger.
- The model now hears telephone-quality audio, as it was trained.
- Faint noise after silence is no longer read as speech.

**Testing page and agent voice** (10 Dec)

- **Dev** page: every pipeline stage live from the browser's microphone.
- Ava's fixed lines spoken by a local synthetic voice (Kokoro-82M).

**Clean-up** (10 Dec)

- Per-second processing in `pipeline.py` is split into named steps, and one function builds the detector for both the server and the evaluation run.

## Where things stand

| | |
|---|---|
| Works | Desk, scripted calls, safety latch, Dev page, Ava's voice |
| Needs re-measuring | The false-handoff numbers were measured **before** the 10 Dec safety and input changes |
| Not tried end to end since 10 Dec | The desk's live line, and our trained model (it was not on the machine used that day) |
| Over target | CPU latency with emotion2vec+ large: 702 ms (target 500 ms) |
| Untuned | Stressed, resigned, bad-audio, silence and sudden-calm thresholds |
| Off | Crying red flag, and skipping sneezes and sniffs |
| Scripted, not detected | Collector tone flag, transcripts, matched-pair view |
| Not done | Locked test run, retraining on live-style features, FastAPI backend, report and video |
| Placeholder | Ava's lines in `backend/voice_lines.json`, until the sales team's text arrives |

Task by task: [PLAN.md](PLAN.md).

## Docs

| Doc | Contents |
|---|---|
| [FEATURES.md](FEATURES.md) | Every screen and widget, how it works, and a glossary |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Pipeline, states, actions, safety latch, server contract |
| [MODEL.md](MODEL.md) | Training, results, limits, how to reproduce them |
| [DATA.md](DATA.md) | Datasets, licences, the locked split |
| [DEMO.md](DEMO.md) | What may be played, demo plan, call scripts, open work |
| [QA.md](QA.md) | Answers for judges, sources |
| [SPEC.md](SPEC.md) | What is being changed in the backend, and why |
| [PLAN.md](PLAN.md) | Tasks and their status |
| [DELIVERABLES.md](DELIVERABLES.md) | What we owe the finals, and its status |

PDFs: [problem statement](Perfios_Problem_Statement.pdf), [Round 1 abstract](Team_ReBased_Lucent_Round1.pdf) (as submitted, not updated), [training report](Lucent_training_report.pdf) (graphs, before the 10 Dec changes).

## Layout

```
backend/    Python: lucent/ (pipeline, latch, rules), scripts/, tests/, results/ (saved numbers)
frontend/   Next.js call desk
docs/       everything written
```

`backend/data/` (datasets, run logs), `backend/models/` (weights) and `frontend/public/voice/` (Ava's audio) are git-ignored, so a fresh clone has none of them.

## Setup

Commands are PowerShell. Start each section from the repository root.

### 1. Backend (Python 3.11)

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

CPU is enough to run the demo. To train, install the CUDA build of torch from pytorch.org first. Do not install `librosa`: Windows Smart App Control blocks its `soxr` dependency and WavLM then fails to load.

emotion2vec+ downloads itself on first run (large is about 1.2 GB).

### 2. Our trained model (best results)

It is private on Hugging Face; ask the team for access. Log in with a read token (`hf auth login`), then, from `backend/`:

```powershell
python -I -c "from huggingface_hub import snapshot_download; snapshot_download('lucent-rebased/calls_e2v_s42', local_dir='models/calls_e2v_s42')"
```

Without it, use `--engine e2v-base` below. It needs no model of ours, but gives no arousal or valence, so the stressed and resigned rules stay off.

### 3. Run the demo server

From `backend/`. Pass `--mic` or `--file call.wav`.

```powershell
python -I scripts/lucent_demo.py --mic --engine e2v-gru --m 0.4
```

Without our model:

```powershell
python -I scripts/lucent_demo.py --mic --engine e2v-base --cpu
```

| Flag | Meaning |
|---|---|
| `--engine e2v-gru --m 0.4` | Our GRU on emotion2vec+ large. Use this one |
| `--engine e2v-base`, `e2v-large --m 0.013` | emotion2vec+ as downloaded |
| `--engine v1` (default) | WavLM + our GRU. Reads live laptop-mic voices as distressed |
| `--cpu` | Force the CPU |
| `--pushy-bot` | Simulate a bot script that keeps asking for payment |
| `--tags` | Sound tagger (needs the extra download below) |

The server's own page is at http://localhost:8765. Each desk run is saved to `backend/data/runs/` (microphone runs also save the audio).

Optional sound tagger: put `mn10_as_mAP_471.pt` from the [EfficientAT releases](https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1) in `backend/models/efficientat_mn10/`, and clone that repo (commit a425fdc, MIT) into `backend/models/efficientat_mn10/code`.

### 4. Ava's voice (once)

Kokoro gets its own environment so it cannot disturb the model's packages. From the repository root:

```powershell
py -3.11 -m venv .venv-tts
```

```powershell
.venv-tts\Scripts\pip install kokoro soundfile
```

```powershell
.venv-tts\Scripts\python -I backend\scripts\render_voice.py
```

The first run downloads the voice model. Run the last command again after editing `backend/voice_lines.json`.

### 5. Call desk (Node.js 20.9 or newer)

From `frontend/`:

```powershell
npm install
```

```powershell
npm run dev
```

Open http://localhost:3000. The scripted calls work without the backend. The live line and the **Dev** page need the demo server running.

## Tests

From `backend/`:

```powershell
python -m pytest tests
```

```powershell
python -I scripts/fuzz_latch.py
```

From `frontend/`: `npm test`, `npm run typecheck`, `npm run build`, `npm run format`.

The fuzz test throws 100,000 random calls at the latch (a few minutes).

## Rules

- Work on your own branch and open a pull request into `main`.
- Never commit data, recordings or model weights. Several licences forbid sharing.
- Never play restricted dataset audio ([DEMO.md](DEMO.md)).
- Change `lucent/latch.py` only with the tests and fuzz test passing, and mirror it in `frontend/src/lib/guard.ts`.
- Never score or tune on the test split.
- All docs go in `docs/`; update an existing one where it fits.
