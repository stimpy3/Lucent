# Spec: Lucent minimal demo (V1, branch `demo/soumil`)

Status: **approved 13 Dec**. Tasks: [tasks/plan.md](../tasks/plan.md).

A cut-down version of the product on `main`. `main` keeps everything removed here, so parts can be brought back one at a time.

References, used as guides and not as hard rules: the "Lucent database, minimal" artifact (11 Dec) and `lucent_flow.pdf` (sales handbook and handoff flow).

## Objective

Show one thing working end to end: an AI agent on a debt-collection call hears **how** the borrower sounds, changes its tone, and hands the call to a person when it hears distress.

Users: the team while developing, then the judges. It runs on one laptop, for one person, with no login.

```
borrower's voice ─┬─> emotion2vec+ large ─> our GRU ─> 5 state scores ─> decision matrix ─┬─> hand off
                  │                                                                       └─> tone ──┐
                  └─> Whisper ─> words ────────────────────────────> Ollama model <───────────────────┘
                                                                          └─> reply, spoken by the browser
```

The words go only to the reply model. They never reach the scores or the matrix.

## Screens

| Route | Screen | What it does |
|---|---|---|
| `/` | **Chats** | Three chats on the left, the open one on the right. Two are fixed mock chats, labelled "sample": one calm call, one that was handed off. The third has **Start talking live** |
| `/talk` | **Talk** | Plain conversation to check mic, Whisper, Ollama and speech. Tap to speak, tap to send. No emotion, no matrix, nothing saved |
| `/matrix` | **Matrix** | The matrix as a table, plus a try-it strip: click states second by second and see the tone, action and lock the real code returns |
| `/dev` | **Dev** | Kept: every pipeline stage, live from the mic. The agent-voice panel goes, because its pre-recorded lines go |

A small top bar links the four. Plain layout, existing colours and UI parts, no new design work.

### The live call

1. **Start talking live** opens the mic. The agent says a fixed greeting that includes "This call is assisted by AI".
2. The borrower talks. Each second, the side panel updates the five state scores, arousal and valence, tone, action and reason.
3. After one quiet second the agent replies: the words and the current tone go to Ollama, and the browser speaks the answer at that tone's speed. The mic is ignored while the agent speaks, as today.
4. When the matrix says hand off, the agent stops mid-sentence, says the fixed handoff line, and the model is not called again. The chat shows "Locked to a person at MM:SS", with the reason.
5. A **Talk to a person** button hands off at once. If the backend connection drops, the chat also shows a handoff.

The person taking over is simulated: the demo ends at the banner.

## Decision matrix

The numbers are the ones already in `latch.py`, `policy.py`, `brief_states.py` and `flags.py`, and they match the PDF. Only the tone columns are new.

**Tone changes**

| Voice | Action | Tone given to the agent | Speed |
|---|---|---|---|
| Calm | continue | warm, normal | 1.0 |
| Calm at 0.70 or more for 3 s in a row, no flag, not cooling down | push for payment today | more persistent: politely ask for a date and amount | 1.1 |
| Stressed | slow down and empathise | slower, reassuring, one question at a time | 0.85 |
| Angry | slow down and empathise | slower, apologetic, let them finish | 0.85 |
| Resigned | slow down and empathise | slowest, gentle, no request for money | 0.8 |
| One distressed or unsure second (a second one hands off) | slow down and empathise | slower, reassuring, no request for money | 0.85 |
| Any of those three for 20 speaking seconds | offer restructuring | apologetic, offer a later date or smaller instalments | 0.85 |
| Calm again, under 10 s | stay on the tense row | same as before | same |
| Calm again, next 60 calm s | continue | warm, no persistence | 1.0 |
| Silent 8 s after a question, or sudden quiet after anger | no pressure, shown on screen | gentle check-in | 0.85 |

**Handoff** (locks for the rest of the call)

| Trigger | Rule |
|---|---|
| Distressed or unsure | 2 of the last 3 speaking seconds. Unsure = confidence under 0.5 |
| Unusable audio | 10 poor seconds in a row |
| Crying | 2 speaking seconds in a row. Works only if the tagger and crying add-on files are present; the screen says when it is off |
| Asked for | The **Talk to a person** button |
| Error in the guard, or a dropped connection | Fails towards a person |

- `latch.py` and `policy.py` stay as they are and still make every decision. `matrix.py` only turns their result into a tone and a speed. Live calls and the Matrix screen run through the same class in it.
- Poor audio drops the persistent tone at once.
- "Warn about consequences" is never requested in this version.

**Changed from the PDF, because you asked for no transcript in the decision:**

- Saying "let me talk to a manager" or "stop calling" no longer hands off. The button replaces it.
- A borrower who calmly says "I can't pay" can still get the persistent tone. The model is told not to push after that, but that is an instruction, not a guarantee.

## The five scores

The GRU gives only three probabilities: calm, angry, distressed. Stressed and resigned are rules that compare the voice with the borrower's own first 15 speaking seconds.

To show five scores, each rule also returns a strength from 0 to 1, where 0.5 is the point at which it fires. The screen marks these two as "rule", since they are not probabilities and the five do not add up to 1. Neither can fire in the first 15 speaking seconds.

## Database

Postgres 17 in Docker only. Three tables, named as in the artifact so the rest can be added later. `backend/db/schema.sql`:

```sql
create table call (
  call_id       text primary key,
  borrower_name text not null,
  overdue       numeric not null,
  started_at    timestamptz not null default now(),
  ended_at      timestamptz,
  status        text not null default 'ai' check (status in ('ai', 'human', 'ended')),
  model_version text not null,
  latched_at_s  real,
  latch_reason  text
);

create table call_second (          -- one row per second of the live call
  call_id text not null references call on delete cascade,
  t       real not null,
  speech  boolean not null,
  calm real, stressed real, angry real, distressed real, resigned real,
  arousal real, valence real,
  state text, red_flag text, action text, tone text,
  latched boolean not null,
  reason  text,
  primary key (call_id, t)
);

create table transcript_line (
  line_id bigint generated always as identity primary key,
  call_id text not null references call on delete cascade,
  at_s    real not null,
  speaker text not null check (speaker in ('ai', 'cust', 'sys')),
  text    text not null
);
```

- Only live calls from the Chats screen are stored. Audio never is.
- Left out: `borrower`, `human_agent`, `payment_promise` and the triggers. The lock is enforced in `latch.py`.
- **Flushing:** `docker compose down -v`, then `up`. The repo has never had a database, only a JSON file for promises, so there is nothing to migrate.

## Tech stack

| Part | Choice | Why |
|---|---|---|
| Emotion | emotion2vec+ large and our GRU `calls_e2v_s42`, m = 0.4 | As asked. `--engine e2v-base` stays as the fallback |
| Reply model | Ollama `qwen2.5:1.5b`, changed with `OLLAMA_MODEL` | About 1 GB, free (Apache 2.0). This Mac has 8 GB of memory |
| Hearing | Whisper `base`, already in the code; `small` if it mishears | Lighter |
| Speaking | The browser's built-in speech | Nothing to install, and it has a speed setting |
| Backend | Python 3.11, FastAPI, `psycopg` (new) | Plain SQL, no ORM |
| Frontend | Next.js 16, React 19, Tailwind | `zustand` and `vitest` removed |

The backend and Ollama run directly on the Mac. Only Postgres is in Docker.

## API

| Endpoint | Does |
|---|---|
| `GET /health` | Engine, and whether the GRU, tagger, Whisper, Ollama and database are ready |
| `POST /talk` | Audio and history in; words heard and reply out (Talk screen) |
| `POST /calls?save=` | Start a call; `save` is on for Chats and off for Dev |
| `POST /calls/{id}/audio` | Audio in, one record per second out |
| `POST /calls/{id}/reply` | The agent's next line and its speed |
| `POST /calls/{id}/asked`, `/handoff`, `/stop` | Question asked; button pressed; call ended |
| `GET /calls/latest` | The last saved live call, so the third chat survives a reload |
| `GET /matrix`, `POST /matrix/run` | The rows; run a list of states through the real code |

## Project structure

```
backend/
  api/         app.py (routes), sessions.py (open calls)
  lucent/      pipeline, brief_states, flags, policy, latch, tagger, cry_addon, asr   (kept)
               model.py   GRU, emotion2vec+ and phone-line code, moved out of scripts/
               matrix.py  tone rows        llm.py  Ollama        store.py  SQL
  db/schema.sql
  tests/
frontend/src/
  app/         page.tsx (Chats), talk/, matrix/, dev/, api/lucent/
  components/  Chats/, Talk/, Matrix/, Dev/, ui/ (only the parts used)
compose.yaml   Postgres only
docs/          stale files removed; README and ARCHITECTURE rewritten at the end
```

**Removed on this branch:** home dashboard, console, promises, borrower account, scripted calls and `guard.ts`, collector tone, ethics and matched-pair panels, the server-side live line, fixed voice lines and `dialog.py`, the WavLM and clip engines, `backend/scripts/`, `backend/results/`, and the backend Docker image.

## Commands

```
docker compose up -d                                   # database, port 5433
ollama serve                                           # if it is not already running
ollama pull qwen2.5:1.5b                               # once
cd backend && python -m api                            # GRU engine by default
cd backend && python -m api --engine e2v-base          # without the GRU weights
cd backend && python -m pytest tests
cd frontend && npm run dev | npm run typecheck | npm run build
```

## Code style

Short functions, plain data, no layers for later. Rules hold no web or database code.

```python
def tone_for(state: str | None, action: str) -> Tone:
    """How the agent should sound, from the voice only. The action has already passed the latch."""
    if action == Action.SLOW_DOWN_EMPATHISE:
        return TONES.get(state, TONES["unsure"])
    return TONES[action]
```

## Testing

Pytest only, with a stand-in for the emotion model. No end-to-end suite.

- Existing latch, flags and pipeline tests stay.
- New: every matrix row gives its tone; after a lock the reply model is never called; the records are identical with speech recognition on and off.
- By hand: each screen once in the browser, and one full live call.

## Success criteria

1. `main` is untouched and the app has exactly four screens.
2. On Talk, a spoken sentence gets a spoken reply.
3. A live call shows a new reading every speaking second without falling behind.
4. Tense speech changes the agent's wording and speed on its next reply.
5. Distress locks the call: the agent stops, says the handoff line and never replies again.
6. Feeding the Matrix screen "distressed, distressed" returns a locked handoff, and nothing after it unlocks.
7. After a live call, all three tables hold its rows, in the Docker database.
8. Tests, typecheck and build pass.

## Boundaries

- **Always:** every action goes through `CallGuard`; mock chats are labelled as samples.
- **Ask first:** changing a threshold, adding a dependency not listed here, anything on `main`.
- **Never:** use words in the decision; commit data or weights; play restricted dataset audio ([DEMO.md](DEMO.md)); touch `CRY_CUT` or the tagger rule.

No login, rate limits or hardening: it runs on one laptop.

## Before building

Found on this Mac on 13 Dec:

- Docker Desktop looks incomplete: its app folder has no contents, so `docker` does not run. Reinstall it.
- Python 3.11 and Node are not installed. Ollama is installed but has no model yet.
- The GRU weights are missing. They are in the team's private Hugging Face repo.
- The GRU engine took 702 ms per update on another laptop. It has not been timed here, or next to Ollama.

## Out of scope (for later)

Hindi replies, promises to pay, borrower records, a real person joining, interrupting the agent, the vulnerable-borrower switch on live calls (it stays on Dev), audio file input, scripted calls, matched pair, evaluation scripts. The finals require the matched pair and the results table, so those still come from `main`.

## Assumptions

Not confirmed one by one; say so if any is wrong.

1. English only. A model this small is weak in Hindi.
2. The GRU weights can be downloaded. Until then the live call runs on `e2v-base`, which cannot detect stressed or resigned.
3. The **Talk to a person** button replaces the spoken "I want a person" trigger.
