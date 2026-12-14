# Lucent

Voice-only borrower distress detection for debt-collection calls (Team ReBased, Perfios × Techfest IIT Bombay, finals 15–18 Dec 2026).

Only 4 docs (merged 8 Dec to keep each topic in one place; don't add new doc files, extend these):
- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md): the whole project in plain English, every decision (states, latch rules, training, metrics, baselines) and the training runs log (section 14). Keep it updated when something is built or decided, including its "Challenges and how we solved them" table.
- [docs/DATASETS.md](docs/DATASETS.md): every dataset, its role (train or test only), emotion-to-state mapping, the locked split, licences. Wins over any other file on data.
- [docs/JUDGE_QA.md](docs/JUDGE_QA.md): answers for judges' questions, the research lessons and all sources. Update it when a decision changes.
- [PLAN.md](PLAN.md): day plan and progress, demo rules (never play BhavVani, OMG-Emotion, Nonspeech7k or EmoTa clips), call scripts.

[README.md](README.md) is only the team's setup page (clone, install, get the model from Hugging Face, who works where). Keep it short; decisions and results never go there.

Also: [Lucent_Abstract.md](Lucent_Abstract.md) (Round 1 abstract, frozen) and [docs/Perfios_Problem_Statement.pdf](docs/Perfios_Problem_Statement.pdf) (the official brief).

Datasets live in `data/` (git-ignored). Never commit data or model weights.

## What goes where (one question decides it)
| If it is about… | Put it in |
|---|---|
| **Data**: a dataset, who's in it, the split, licences, data bias/balance problems | DATASETS.md (section 9 = data challenges) |
| **Model, training, testing**: a run, a result, a test of a cause, a training/test challenge | HOW_IT_WORKS.md (section 14 = runs and tests; "Challenges" table = one row per problem and fix) |
| **A source or a judge's likely question** | JUDGE_QA.md |
| **What to do and when, and the demo** | PLAN.md |
| **Graphs** | Never written by hand: `scripts/make_report.py` rebuilds `docs/report/Lucent_training_report.pdf` from saved results |

A challenge that is both (e.g. Hindi calm misread): full detail where its fix lives, one line pointing there in the other doc.

## Since 10 Dec (`dev/soumil`)
- Code is in `backend/` and `frontend/`; paths such as `lucent/` and `scripts/` mean `backend/lucent/`, `backend/scripts/`.
- More docs exist in `docs/` (listed in [docs/README.md](docs/README.md)). The four above stay; restructure only after, and never by deleting content.
- Change `backend/lucent/latch.py` and `frontend/src/lib/guard.ts` together; `backend/tests/test_latch_sync.py` checks it.
- Crying is in the final version (13 Dec), through the crying add-on. `CRY_CUT` stays `None`; don't change either without asking.
