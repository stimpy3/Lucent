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
- Stressed and resigned are indicators only. Sudden calm after anger is shown and blocks pressure, but does not lock the call. No answer to a question is only recorded.
- Clipped or dropping audio is skipped with no pressure meanwhile; 10 s of it hands off.
- A test holds the desk's copy of the latch to the backend's.
- The model now hears telephone-quality audio, as it was trained.
- Faint noise after silence is no longer read as speech.

**Testing page and agent voice** (10 Dec)

- **Dev** page: every pipeline stage live from the browser's microphone.
- Ava's fixed lines spoken by a local synthetic voice (Kokoro-82M).

**Service, voice conversation and evaluation** (10 Dec, later)

- Backend API (FastAPI, `backend/api/`) replaces the demo server and its web page. Docker files for it.
- **Talk** screen: Ava hears you (Whisper), answers aloud in Hindi or English, and the safety latch limits her. "Pressure more" can be refused.
- Sound tags shown. Adult crying hands off; a sigh or heavy breathing tips raised distress over.
- Desk: use an audio file, check a collector recording's tone, promises kept across restarts.
- Code to cut training features as the live system does, and to write the results table.

**Clean-up** (10 Dec)

- Per-second processing in `pipeline.py` is split into named steps, and one function builds the detector for both the server and the evaluation run.

## Where things stand

| | |
|---|---|
| Works | Desk, scripted calls, safety latch, Dev page, Talk screen, backend API |
| Needs re-measuring | The false-handoff numbers were measured on 9 Dec, before these changes, not re-tested yet |
| Not tried | Docker (not installed on the build laptop), our trained model, the desk's live line with a real file |
| Over target | CPU latency with emotion2vec+ large: 702 ms (target 500 ms). emotion2vec+ base: about 200–320 ms |
| Untuned | Stressed, resigned, bad-audio, silence, sudden-calm and crying thresholds |
| Waiting for data | Retraining, results table, locked test run |
| Placeholder | Ava's lines in `backend/voice_lines.json`, until the sales team's text arrives |

Everything not built yet: [DELIVERABLES.md](DELIVERABLES.md#features-not-built-yet). Task by task: [PLAN.md](PLAN.md).

## Docs

| Doc | Contents |
|---|---|
| [HOW_IT_WORKS.md](HOW_IT_WORKS.md) | The whole project in plain English, every decision, challenges (10b), run log (14) |
| [DATASETS.md](DATASETS.md) | Every dataset, the locked split, licences (wins on data) |
| [JUDGE_QA.md](JUDGE_QA.md) | Judges' questions, research lessons, sources |
| [../PLAN.md](../PLAN.md) | Day plan, demo rules, call scripts |
| [FEATURES.md](FEATURES.md) | Every screen and widget, how it works, and a glossary |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Pipeline, states, actions, safety latch, server contract |
| [MODEL.md](MODEL.md) | Training, results, limits, how to reproduce them |
| [DATA.md](DATA.md) | Datasets, licences, the locked split |
| [DEMO.md](DEMO.md) | What may be played, demo plan, call scripts, open work |
| [QA.md](QA.md) | Answers for judges, sources |
| [SPEC.md](SPEC.md) | What is being changed in the backend, and why |
| [PLAN.md](PLAN.md) | Tasks and their status |
| [DELIVERABLES.md](DELIVERABLES.md) | What we owe the finals, its status, and what is not built |
| [REPORT.md](REPORT.md) | Draft of the technical report |
| [RESULTS.md](RESULTS.md) | Final results against the brief's success metrics, for sharing |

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

### 3. Run the backend

From `backend/`:

```powershell
python -m api --engine e2v-gru --m 0.4
```

Without our model:

```powershell
python -m api --engine e2v-base --cpu
```

| Flag | Meaning |
|---|---|
| `--engine e2v-gru --m 0.4` | Our GRU on emotion2vec+ large. Best accuracy, slow on CPU |
| `--engine e2v-base` (default), `e2v-large --m 0.013` | emotion2vec+ as downloaded |
| `--engine v1` | WavLM + our GRU. Reads live laptop-mic voices as distressed |
| `--cpu` | Force the CPU |
| `--asr small` (default), `base`, `none` | Speech recognition for the Talk screen |
| `--mic`, `--file call.wav` | Source of the desk's live line. A file can also be sent from the desk |
| `--pushy-bot` | Live line: a bot script that keeps asking for payment |
| `--save-audio` | Keep microphone audio in `backend/data/runs/` (off by default) |

**Sarvam (Ava hears, replies and speaks):** copy `.env.example` to `.env` at the repository root and put your key in it. It is a paid API: each reply uses credits, and audio and words leave the laptop. `--offline` turns it off.

For offline use, speech recognition is downloaded once (about 1 GB), from `backend/`:

```powershell
python -m lucent.asr small
```

The crying red flag and sound tagger turn on when their files are present: put `mn10_as_mAP_471.pt` from the [EfficientAT releases](https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1) in `backend/models/efficientat_mn10/`, and clone that repo (commit a425fdc, MIT) into `backend/models/efficientat_mn10/code`.

**In Docker** (CPU, from the repository root; not yet tried):

```powershell
docker compose up --build
```

`backend/models/` and `backend/data/` are mounted, not built into the image. A container has no microphone, so use the browser pages or send a file.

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

Open http://localhost:3000. The scripted calls work without the backend. The live line, **Dev** and **Talk** need it running.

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

## Results table

From `backend/`, with the datasets in place. Validation as often as needed; the test set once.

```powershell
python scripts/evaluate.py --engine e2v-gru --m 0.4 --split val
```

```powershell
python scripts/evaluate.py --engine e2v-gru --m 0.4 --split test --final
```

To retrain on features cut as the live system cuts them: `python -I scripts/extract_e2v.py --live`, then train with `LUCENT_FEATS=e2v_large_live` (see [MODEL.md](MODEL.md)). Not yet run on real data, and only the large encoder is handled.

## Rules

- Work on your own branch and open a pull request into `main`.
- Never commit data, recordings or model weights. Several licences forbid sharing.
- Never play restricted dataset audio ([DEMO.md](DEMO.md)).
- Change `lucent/latch.py` only with the tests and fuzz test passing, and mirror it in `frontend/src/lib/guard.ts`.
- Never score or tune on the test split.
- All docs go in `docs/`; update an existing one where it fits.
