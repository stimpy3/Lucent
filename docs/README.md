# Lucent

Voice-only borrower distress detection for debt-collection calls. An AI agent, Ava, talks to a borrower. Lucent listens to **how** the borrower sounds, changes Ava's tone to match, and hands the call to a person when it hears distress. The words never change a score or open pressure: they are used for Ava's replies and tickets, and can only send a call to a person (asking to stop, refusing the latest date).

Team ReBased, Perfios × Techfest IIT Bombay, Problem 1. Finals 15–18 Dec 2026.

This is a small demo of that one idea, built on `demo/soumil` and merged into `main`. The training code, saved results, scripted calls and the full call desk are not in it: they are in the full version (commit `4b29ad2`, `main` before this demo was merged). The scripts behind the 12 Dec test numbers are at commit `e8f7b1e` (branch `langgraph-flow`).

| Screen | What it does |
|---|---|
| **Chats** (`/chats`, where the app opens) | Two sample chats and three made-up borrowers you can call, with scores, tone, allowed actions, a graph of the voice and the ticket beside it. A handoff opens a popup |
| **Talk** (`/talk`) | The call screen: pick a borrower and Hindi or English, speak with Ava, and watch the call's route, the voice reading and what she may do. A report comes up at the end. Needs `SARVAM_API_KEY` |
| **Tickets** | What every call ended in, as a table or a board by closing date |
| **Matrix** | The decision table, and a strip to try it second by second |
| **Dev** | Every stage of the pipeline, live from the microphone |

The top bar also has an **Ethics & fairness** note.

## Set up (once)

You need Python 3.11, Node 20.9 or newer, [Ollama](https://ollama.com) and Docker Desktop. The commands are for a Mac, from the repository root. On Windows, use `py -3.11` for `python3.11` and `.venv\Scripts\python` for `.venv/bin/python`.

```bash
cd backend && python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

```bash
cd frontend && npm install
```

The reply model (about 1 GB) and the speech recogniser:

```bash
ollama pull qwen2.5:1.5b
```

```bash
cd backend && .venv/bin/python -m lucent.asr
```

Our emotion model is private on Hugging Face: ask the team for access and log in with `backend/.venv/bin/hf auth login`. Then:

```bash
cd backend && .venv/bin/hf download lucent-rebased/calls_e2v_s42 --local-dir models/calls_e2v_s42
```

emotion2vec+ (about 1.2 GB) downloads itself the first time the backend starts. After that, everything runs offline.

Do not install `librosa`: the code stands in for it.

For Ava in Hindi and English, put `SARVAM_API_KEY` (and, optionally, `GROQ_API_KEY`) in a `.env` file at the repository root. The borrower's audio and words then go to those services. Without the key she speaks English and everything stays on the laptop. With a Sarvam key, each step has a backup: Sarvam, then Groq, then the Ollama model (which words English lines only; a Hindi line falls back to the fixed one). Groq reads the replies first, then Sarvam, then Ollama. Whisper hears if Sarvam cannot.

## Run

Docker Desktop must be open. Use one terminal each, and leave out `ollama serve` if Ollama is already running.

```bash
docker compose up -d
```

```bash
ollama serve
```

```bash
cd backend && .venv/bin/python -m api
```

```bash
cd frontend && npm run dev
```

Wait until the backend prints `API on http://127.0.0.1:8765`, then open http://localhost:3000 in Chrome and allow the microphone. Use headphones: you can talk over Ava, and on speakers she would hear herself (or untick **Talk over Ava**).

| If | Then |
|---|---|
| Our model is missing | `python -m api --engine e2v-base`. It cannot hear stressed or resigned |
| Whisper mishears | `python -m lucent.asr small` once, then `python -m api --asr small`. Slower |
| You want another reply model | Start the backend with `OLLAMA_MODEL=<name>` set |
| Docker is not running | Everything works, but calls and tickets are not saved |
| You want to delete every saved call and ticket | `docker compose down -v`, then `docker compose up -d`, then restart the backend to get the sample tickets back |

### Answer a real phone call (optional)

An iPhone with the Linphone app calls the laptop over the same Wi-Fi. No number, no account. Ava's voice needs the separate `.venv-tts` environment with Kokoro (the Mac's own voice is used without it), and the Mac's firewall may ask once whether to allow Python. With `SARVAM_API_KEY` set, the call uses Sarvam's voice, so neither Kokoro nor a Mac is needed.

```bash
cd backend && .venv/bin/python -m phone --ip <this Mac's Wi-Fi address>
```

In Linphone, add a SIP account: username and password anything, domain `<that address>:5090`, transport **UDP**, and set **media encryption to None** (or it hangs up at once). Then dial `ava`. Open Chats on the laptop: the call appears in the list. `--borrower <id>` picks one of the three; `--no-barge-in` stops callers cutting Ava off; `--mac-voice` uses the Mac's voice. On this branch, the **Call** button on the Talk page rings the phone while `python -m phone` is running (without it, or with `LUCENT_RING=0` in `.env`, the button makes a browser call as before). Add `--call-me` and Ava rings the phone instead (once Linphone has logged in; keep it open on screen, as iOS stops a closed app from ringing). The phone and the laptop must be on the same network, and a hotspot is safer than venue Wi-Fi.

## Branches

| Branch | What goes there |
|---|---|
| `main` | The demo: tested and working. Only fixes, with their tests |
| `next-version` | Changes to the agent and decision matrix for after the demo ([HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 17 there). Take `main` into it after each fix |

## Check

```bash
cd backend && .venv/bin/python -m pytest -q tests
```

```bash
cd frontend && npm test && npm run typecheck && npm run build
```

## Layout

```
backend/api/        the routes and the open calls
backend/lucent/     the model, the rules, the safety latch, the matrix, Whisper, Ollama, tickets, saving
backend/phone/      a real phone call: the SIP phone, the call loop, interruption, Ava's voice
backend/db/         the six tables
frontend/src/       the five screens
compose.yaml        Postgres, the only thing in Docker
docs/, tasks/       everything written
```

`backend/models/` (weights) and `backend/data/` (datasets) are git-ignored.

## Docs

| Doc | Contents |
|---|---|
| [SPEC-demo.md](SPEC-demo.md) | What this demo is, its decision matrix, and how it did against its success criteria |
| [SPEC-barge-in.md](SPEC-barge-in.md) | Letting the borrower talk over Ava |
| [ARCHITECTURE.md](ARCHITECTURE.md) | How the demo works: pipeline, states, safety latch, endpoints |
| [DEMO.md](DEMO.md) | What may be played, the demo script, what to check before going on stage |
| [HOW_IT_WORKS.md](HOW_IT_WORKS.md) | The whole project in plain English, every decision, challenges (10b), run log (14) |
| [DATASETS.md](DATASETS.md) | Every dataset, the locked split, licences (wins on data) |
| [MODEL.md](MODEL.md) | Training, results, limits. The scripts it names are at commit `4b29ad2` |
| [RESULTS.md](RESULTS.md) | Test results, which settings they are for, and the commit that reproduces them |
| [JUDGE_QA.md](JUDGE_QA.md) | Judges' questions, research lessons, sources |
| [DELIVERABLES.md](DELIVERABLES.md) | What we owe the finals and its status |
| [REPORT.md](REPORT.md) | Draft of the technical report |

PDFs: [problem statement](Perfios_Problem_Statement.pdf), [Round 1 abstract](Team_ReBased_Lucent_Round1.pdf) (as submitted), [training report](Lucent_training_report.pdf).

## Rules

- Never commit data, recordings or model weights. Several licences forbid sharing.
- Never play restricted dataset audio ([DEMO.md](DEMO.md)).
- Never score or tune on the test split.
- Change `lucent/latch.py` only with its tests passing. The full call desk at commit `4b29ad2` has an older copy, in `frontend/src/lib/guard.ts`.
- All docs go in `docs/`; update an existing one where it fits.

## Reproducing the reported numbers

The technical report is [report/Lucent_technical_report.pdf](report/Lucent_technical_report.pdf). The datasets and model weights are not in the repository ([DATASETS.md](DATASETS.md) lists where each comes from).

| Numbers | Code and saved results | Run (from `backend/`) |
|---|---|---|
| Locked test (13 Dec) | branch `langgraph-flow`, commit `e8f7b1e` | `scripts/test_final.py`, once per quarter |
| 15 Dec follow-ups | branch `results-15dec` | `scripts/final_tables.py` (tables), `scripts/baseline_test_e2v.py` (emotion2vec+ as downloaded), `scripts/baseline_test.py` (eGeMAPS), `scripts/train_debias.py` (de-biasing), `scripts/test_omg_svarah.py` (human ratings, calm Indian English), `scripts/word_probe.py` |

The follow-ups ran after the locked test; the de-biased model was chosen on validation and is not the one in the demo.
