# Lucent

Voice-only borrower distress detection for debt-collection calls. Lucent listens to how the borrower sounds, not what they say. Once it hears distress, pressure is locked out in code and the call goes to a person.

Team ReBased, Perfios × Techfest IIT Bombay, Problem 1. Finals 15–18 Dec 2026.

## Docs

| Doc | Contents |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | States, actions, safety latch, live pipeline, call desk |
| [MODEL.md](MODEL.md) | Training, results, limits, how to reproduce them |
| [DATA.md](DATA.md) | Datasets, licences, the locked split |
| [DEMO.md](DEMO.md) | What may be played, demo plan, call scripts, open work |
| [QA.md](QA.md) | Answers for judges, sources |
| [SPEC.md](SPEC.md) | Backend changes |
| [PLAN.md](PLAN.md) | Tasks and their status |

PDFs: [problem statement](Perfios_Problem_Statement.pdf), [Round 1 abstract](Team_ReBased_Lucent_Round1.pdf) (as submitted, not updated), [training report](Lucent_training_report.pdf) (graphs).

## Layout

```
backend/    Python: lucent/ (pipeline, latch, rules), scripts/, tests/, results/ (saved numbers)
frontend/   Next.js call desk
docs/       everything written
```

`backend/data/` (datasets, run logs) and `backend/models/` (weights) are git-ignored.

## Setup

### Backend (Python 3.11)

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

CPU is enough to run the demo. To train, install the CUDA build of torch from pytorch.org first. Do not install `librosa`: Windows Smart App Control blocks its `soxr` dependency and WavLM then fails to load.

The trained model is private on Hugging Face. Log in with a read token (`hf auth login`), then, from `backend/`:

```powershell
python -I -c "from huggingface_hub import snapshot_download; snapshot_download('lucent-rebased/calls_e2v_s42', local_dir='models/calls_e2v_s42')"
```

emotion2vec+ large (about 1.2 GB) downloads itself on first run.

Optional sound tagger (`--tags`): put `mn10_as_mAP_471.pt` from the [EfficientAT releases](https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1) in `models/efficientat_mn10/`, and clone that repo (commit a425fdc, MIT) into `models/efficientat_mn10/code`.

### Run the demo server

From `backend/`. Always pass `--m 0.4` with this engine.

```powershell
python -I scripts/lucent_demo.py --mic --engine e2v-gru --m 0.4
```

`--file call.wav` plays a file instead of the microphone. `--cpu` forces the CPU, `--pushy-bot` simulates a bot script that keeps asking for payment, `--tags` shows sounds heard. The server's own page is at http://localhost:8765. Each run is saved to `backend/data/runs/`.

| `--engine` | What it is |
|---|---|
| `e2v-gru` | Our GRU on emotion2vec+ features. Use this one |
| `e2v-large --m 0.013` | emotion2vec+ as downloaded; needs no model of ours |
| `v1` (default) | WavLM + our GRU. Reads live laptop-mic voices as distressed |

### Frontend (Node.js 20.9 or newer)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. Also: `npm test`, `npm run typecheck`, `npm run build`, `npm run format`.

The **Dev** button (top left, or `/dev`) shows every pipeline stage live from the browser's microphone. The demo server must be running.

### Tests

From `backend/`:

```powershell
python -m pytest tests
```

```powershell
python -I scripts/fuzz_latch.py
```

The first is quick; the second throws 100,000 random calls at the latch (about 6.5 minutes).

## Rules

- Work on your own branch and open a pull request into `main`.
- Never commit data, recordings or model weights. Several licences forbid sharing.
- Never play restricted dataset audio ([DEMO.md](DEMO.md)).
- Change `lucent/latch.py` only with the tests and fuzz test passing, and mirror it in `frontend/src/lib/guard.ts`.
- Never score or tune on the test split.
- Update these docs in place; don't add new doc files.
