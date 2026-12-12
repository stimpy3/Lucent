# Implementation plan: Lucent minimal demo

Source spec: [docs/SPEC-demo.md](../docs/SPEC-demo.md). Tasks with their checks: [todo.md](todo.md).

Status: **waiting for approval**.

## Overview

Cut the app down to four screens (Chats, Talk, Matrix, Dev), then add what is new: a small Ollama model that talks, a matrix that sets its tone, a live call with handoff, and a three-table Postgres database in Docker.

**The bar is a working demo on one laptop.** Simple code, the fewest files. No login, permissions, rate limits, retries, migrations, CI, or handling for cases the demo cannot reach. The one rule that is not relaxed is the safety latch, because the brief asks for it.

## Decisions

- **Cut first, then build.** New screens go into a small codebase, and nothing is built on code that is about to go.
- **Check the risky part first.** If the emotion model cannot keep up on this Mac, the engine changes before anything depends on it.
- **The latch stays as it is.** `latch.py`, `policy.py`, `flags.py` and `CRY_CUT` are not edited. `matrix.py` only turns their answer into a tone.
- **One reply function.** Talk calls it with no tone, the live call with one. After a lock it is not called at all.
- **The "more persistent" tone is on by default** in live calls, so it shows whenever the latch allows it.
- **The database comes after the live call works.** If it is down, the call still runs and the screen says it was not saved.
- **One commit per task** on `demo/soumil`. Nothing is pushed or merged unless you ask.

## Order

```
1 set up Mac ─> 2 model keeps up?
                     │
3 cut frontend ─> 4 Talk + Ollama ─> 5 move model code ─> 6 cut backend
                                                              │
                        ┌─────────────────────────────────────┤
              7 matrix rules ─> 8 Matrix screen         9 five scores
                        │                                     │
                        └──> 10 Chats page ─> 11 live call <──┘
                                                  │
                                 12 handoff ─> 13 database ─> 14 docs, full run
```

Tasks 3 and 5 to 9 do not need the GRU weights, so they can go ahead while you get them.

## Phases

| Phase | Tasks | At the end |
|---|---|---|
| A. Ready | 1–2 | Everything runs here, and we know which engine to use |
| B. Small | 3–6 | Talk and Dev work in a much smaller codebase |
| C. Decide | 7–9 | Matrix screen works, five scores on Dev |
| D. Live call | 10–13 | Full call with tone changes, handoff and saved rows |
| E. Finish | 14 | Docs match the code, every success criterion checked |

## Risks

| Risk | Impact | What we do |
|---|---|---|
| emotion2vec+ large, Whisper, Ollama, Postgres and the browser share 8 GB | High | Task 2 measures it. Then in order: the Mac's GPU, Whisper `base`, `e2v-base` |
| GRU weights not available | High | `e2v-base` with one flag. Stressed and resigned cannot be shown |
| The small model ignores its tone or asks for money anyway | Medium | Short prompt, short replies. Slower speech works whatever it says, and after a lock it is not called |
| A calm voice is read as distressed on this mic | Medium | Try two or three voices in task 2. Thresholds are not changed without asking |
| The agent's voice is picked up by the mic | Medium | The mic is ignored while it speaks, as today. Use headphones |
| Finals start on 15 Dec and need a matched pair and results table | High | Not in this plan. They still come from `main` |

## Docs removed on 13 Dec

All are still on `main`. Merging this branch would delete them there too.

| Removed | Why |
|---|---|
| `PLAN.md` | Day plan for 5–14 Dec. Demo rules and scripts are in `docs/DEMO.md`. **Its locked-test rules and open team decisions are unfinished: use the copy on `main`** |
| `docs/PLAN.md`, `docs/SPEC.md` | The 10 Dec backend work, replaced by this plan and spec |
| `docs/FEATURES.md` | Described the screens being removed |
| `docs/DATA.md`, `docs/QA.md` | Short copies of `DATASETS.md` and `JUDGE_QA.md` |
| `Lucent_Abstract.md` | The submitted PDF is in `docs/` |

Kept because the finals need them: `HOW_IT_WORKS`, `DATASETS`, `JUDGE_QA`, `MODEL`, `DEMO`, `DELIVERABLES`, `REPORT` and the PDFs. `README` and `ARCHITECTURE` are rewritten in task 14.

## Needed from you

1. Reinstall Docker Desktop.
2. An OK to install Python 3.11 and Node with Homebrew.
3. Log in to Hugging Face and download the GRU weights.
