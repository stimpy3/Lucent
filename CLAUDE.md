# Lucent

Voice-only borrower distress detection for debt-collection calls (Team ReBased, Perfios × Techfest IIT Bombay, finals 15–18 Dec 2026).

Main docs (extend these rather than adding files; the full list is in [docs/README.md](docs/README.md)):
- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md): the whole project in plain English, every decision (states, latch rules, training, metrics, baselines) and the training runs log (section 14). Keep it updated when something is built or decided, including its "Challenges and how we solved them" table.
- [docs/DATASETS.md](docs/DATASETS.md): every dataset, its role (train or test only), emotion-to-state mapping, the locked split, licences. Wins over any other file on data.
- [docs/JUDGE_QA.md](docs/JUDGE_QA.md): answers for judges' questions, the research lessons and all sources. Update it when a decision changes.
- [docs/DEMO.md](docs/DEMO.md): demo rules (never play BhavVani, OMG-Emotion, Nonspeech7k or EmoTa clips), call scripts.
- [docs/SPEC-demo.md](docs/SPEC-demo.md) and [tasks/plan.md](tasks/plan.md): the minimal demo on `demo/soumil`, and its tasks.

[docs/README.md](docs/README.md) is only the team's setup page (clone, install, get the model from Hugging Face, who works where). Keep it short; decisions and results never go there.

Also: [docs/Team_ReBased_Lucent_Round1.pdf](docs/Team_ReBased_Lucent_Round1.pdf) (Round 1 abstract, frozen) and [docs/Perfios_Problem_Statement.pdf](docs/Perfios_Problem_Statement.pdf) (the official brief).

Datasets live in `data/` (git-ignored). Never commit data or model weights.

## What goes where (one question decides it)
| If it is about… | Put it in |
|---|---|
| **Data**: a dataset, who's in it, the split, licences, data bias/balance problems | DATASETS.md (section 9 = data challenges) |
| **Model, training, testing**: a run, a result, a test of a cause, a training/test challenge | HOW_IT_WORKS.md (section 14 = runs and tests; "Challenges" table = one row per problem and fix) |
| **A source or a judge's likely question** | JUDGE_QA.md |
| **What to do and when** | tasks/plan.md |
| **The demo: what may be played, scripts** | DEMO.md |
| **Graphs** | Never written by hand: `scripts/make_report.py` (commit `4b29ad2`) rebuilds `docs/report/Lucent_training_report.pdf` from saved results |

A challenge that is both (e.g. Hindi calm misread): full detail where its fix lives, one line pointing there in the other doc.

## The demo (built on `demo/soumil` 13 Dec, merged into `main` 15 Dec)
- The minimal demo: five screens, described in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). `scripts/`, `results/`, training and the call desk are not in this code: they are at commit `4b29ad2` (12 Dec test scripts: `e8f7b1e`).
- The transcript is for Ava's replies (`lucent/llm.py`) and the tickets (`lucent/tickets.py`) only, never for the emotion model, the matrix, the tone or the handoff, not even indirectly. `tests/test_matrix.py` checks the imports. Live calls and the Matrix screen share `lucent/matrix.py`.
- The database is Postgres in Docker only. Keep the code small: no login, hardening or deployment.

## Since 10 Dec (`dev/soumil`)
- Code is in `backend/` and `frontend/`; paths such as `lucent/` and `scripts/` mean `backend/lucent/`, `backend/scripts/`.
- More docs exist in `docs/` (listed in [docs/README.md](docs/README.md)). The four above stay; restructure only after, and never by deleting content.
- `backend/lucent/latch.py` is the only latch in this code. The full call desk at commit `4b29ad2` has an older copy in `frontend/src/lib/guard.ts`.
- Crying is being tested by the team: leave `CRY_CUT` and the tagger rule alone.
