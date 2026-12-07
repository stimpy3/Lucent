# Lucent

Voice-only borrower distress detection for debt-collection calls (Team ReBased, Perfios × Techfest IIT Bombay, finals 15–18 Dec 2026).

Read these first:
- [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md): the whole project in plain English. Keep it updated when something is built or decided, including its "Challenges and how we solved them" table.
- [DEMO.md](DEMO.md): rules for what audio may be played or shown. Never play BhavVani, OMG-Emotion or EmoTa clips.
- [CHECKLIST.md](CHECKLIST.md): the 10-day plan and progress.
- [docs/DATASETS.md](docs/DATASETS.md): every dataset, its role (train or test only) and licence. Wins over any other file.
- [docs/protocol.md](docs/protocol.md): decided labels, splits, metrics and safety-latch rules.
- [docs/JUDGE_QA.md](docs/JUDGE_QA.md): answers for judges' questions, with the papers behind them. Update it when a decision changes.
- [docs/RESEARCH.md](docs/RESEARCH.md): how others build emotion detection; lessons and sources.
- [docs/Perfios_Problem_Statement.pdf](docs/Perfios_Problem_Statement.pdf): the official brief.

Datasets live in `data/` (git-ignored). Never commit data or model weights.
