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

<!-- BEGIN AWS Agent Toolkit rules -->
# AWS Guidance

- Where these AWS rules conflict with the project's own instructions, the
  project's instructions take precedence.
- Prefer the AWS MCP Server for AWS interactions — it provides sandboxed
  execution, observability, and audit logging. If unavailable, use the
  AWS CLI directly.
- For any AWS task or question — building, configuring, migrating, debugging,
  or operating a service, writing SDK code, authoring CDK/CloudFormation, or
  answering how a service works — first call `aws___search_documentation` with
  topic `agent_skills` and load the matching skill with `aws___retrieve_skill`.
  Do this even when you believe you know the answer: skills carry current
  service behavior that your training may not. Prefer the skill's guidance over
  general knowledge. Skip it only for work that does not involve AWS.
- When uncertain about specific AWS details (API parameters, permissions,
  limits, error codes), verify against documentation rather than guessing.
  State uncertainty explicitly if you cannot confirm.
- Before reporting a count, a total, or that something does not exist, read
  every page of the results and search every Region and scope where it could
  be. If you could not, say the result is partial and name what you checked.
- To say what a system currently does, read what the runtime uses: the
  completed deployment, the alias or version that is invoked, the template the
  stack is running. A newer stored version, a draft, or a description field is
  not evidence of live behavior.
- Present a cause as confirmed only if data, configuration, or logs you read
  show it. Label anything else as unverified, and say what you would check
  next.
- Before you interpret the records that show a failure, such as error log
  lines, failed executions, or table items, read one of them whole, with
  every field. Don't truncate messages or select fields in your own code
  until you have.
- When an error says a value was undefined, null, empty, or missing, find
  the input, query result, or item that supplied that value. If the account
  shows why it was empty, such as no item matching the key, read that
  before you call the cause unverified.
- When a field in a record you read explains the result, such as an error
  counter, an empty array, a null, or a state value, name the field and its
  exact value in the answer, and say which record it came from.
- When the user asks a specific question or names a suspected cause, confirm
  or rule out each cause they raised, and do not offer alternatives your evidence
  does not support.
- When creating infrastructure, prefer infrastructure-as-code (AWS CDK or
  CloudFormation) over direct CLI commands.
- When working with infrastructure, follow AWS Well-Architected Framework
  principles.
- Do not use em dashes in AWS resource names or descriptions. Use
  hyphens instead.

## Before you conclude

- Before deciding the AWS account can't hold what the request asks for,
  look. List the places it could live, such as S3 buckets, databases, and
  log groups, and read what is there.
- Don't conclude that records are missing from metadata, such as a
  creation date or a stored-bytes count, or from one query that failed or
  came back empty. Read the records another way, across the full time
  range, before reporting them absent.
- A tool's own error is evidence. If a call the answer depends on fails
  with expired or missing credentials or AccessDenied, report that error
  and what it blocks, and don't overrule it with another check. Searching
  other Regions is for finding resources, not for retrying an auth error.
  Retry throttling with backoff before you report it.

## Secret Safety

- MUST load the `aws-secrets-manager` skill first for any secret,
  credential, API key, token, or password task. MUST NOT call
  `secretsmanager get-secret-value` or `batch-get-secret-value`, and MUST
  NOT hit the Secrets Manager Agent daemon directly. MUST use
  `{{resolve:secretsmanager:secret-id:SecretString:json-key}}` with
  `asm-exec` so the secret resolves at runtime without entering context.

<!-- END AWS Agent Toolkit rules -->
