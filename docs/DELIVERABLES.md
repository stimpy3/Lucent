# Deliverables

What we owe the finals (15–18 Dec 2026), from the [problem statement](Perfios_Problem_Statement.pdf) and what we promised in our [Round 1 abstract](Team_ReBased_Lucent_Round1.pdf). Status at the end of 10 Dec. Task numbers are from `docs/PLAN.md` at commit `4b29ad2`, and `main` in the 13 Dec note below means that commit.

**13 Dec:** on `demo/soumil` four rows below have changed: free conversation with a language model works (Ollama), Ava says the call is assisted by AI, saved calls use Postgres in Docker, and our GRU runs at about 160 ms per update on the demo Mac's CPU. The matched pair, results table, video and report are still open and come from `main`. Later that day the branch got back a handoff popup, a graph of energy and mood, a state per turn, update times and the ethics note, so the live demo no longer needs `main` for those.

**Done** = works today. **Partly** = something works, not all of it. **No** = not built.

**15 Dec:** `demo/soumil` is merged into `main`, which is what we submit. **14 Dec:** the submission is this demo. Test results are in [RESULTS.md](RESULTS.md) (12 Dec settings, reproduced from `e8f7b1e`), and the report is [REPORT.md](REPORT.md). The rows below up to "Rules from the brief" are current; the tables after that are from 10 Dec. Still open, all needing people: the matched pair, the calm-call count, the video and slides.

## Submissions

| Deliverable | Rule | Status | Task |
|---|---|---|---|
| Code repository with README | Setup, how to run the demo, **how to reproduce every reported number** | Done: reproduction needs the datasets and commit `e8f7b1e` | T10, T27 |
| Technical report | 6 pages at most: framing, assumptions, data, approach, every metric, limitations, ethics | Written ([REPORT.md](REPORT.md)); check the page count when exporting | T28 |
| Results summary table | One row per metric: value, test set, baseline. "not attempted" where skipped | Done ([RESULTS.md](RESULTS.md)), for the 12 Dec settings | T10 |
| Demo video | 3 minutes at most, backup for the live demo | No | T29 |
| Presentation | 20 minutes with live demo, 5 minutes of questions | No | T29 |

## Live demo

| Deliverable | Status | Task |
|---|---|---|
| Play or stream at least one call | Done | |
| Include one matched-text pair, through the real model | Not recorded yet: script and player ready ([DEMO.md](DEMO.md)) | T17 |
| Affect track, alerts and recommended action updating live | Done | T6–T9 |
| Ethics and fairness note on how distress leads to handoff in code | Done on `demo/soumil`, with the borrower profile (13 Dec) | T19 |

## Minimum Viable

| Requirement | Status | Task |
|---|---|---|
| File or microphone in; arousal/valence track and a state per turn | Done (Dev page plays a file) | T6–T9 |
| Distress alert, human handoff, the four actions | Done | |
| CCC and UAR on a speaker-independent held-out set | Done, 12 Dec settings | T10 |
| Content-invariance test | Done; no Indian-English set | T26, T10 |
| Fairness breakdown | Partly: gender; age on 11 people; region not measured | T10 |

## Success metrics

| Metric | Today | Task |
|---|---|---|
| CCC for arousal and valence, held-out | 0.80 / 0.49, against another model's scores | T10 |
| UAR for states, held-out | 0.50 on single clips | T10 |
| Content-invariance against a text-only model | 0.51 against 0.36 | T26 |
| PTP-kept power over transcript-only (stretch) | not attempted | cut |
| Distress recall at a stated false-alarm rate | 96.5% of calls at 21.1% wrong handoffs, trained languages | T10 |
| Fairness gaps: gender, age band, region | Gender and age only | T10 |
| Latency per update under 500 ms on a laptop CPU | 170 ms median on an M2 (generated tone, no tagger); 702 ms on another laptop | T6 |

## Rules from the brief

| Rule | Status |
|---|---|
| No input can produce an escalation once distress or vulnerability is detected, shown in code | Done (`latch.py`, fuzz test) |
| Update at least once a second | Done |
| Telephone-quality audio | Done (G.711). AMR-NB needs ffmpeg |
| At least one Indian language or Indian English | Partly: not yet reported on held-out data |
| At least one simple baseline | Partly: eGeMAPS on validation only |
| Annotation protocol and inter-annotator agreement for self-labelled data | No: applies once we record the matched set (T26) |
| Cite every dataset and respect its licence | Done ([DATASETS.md](DATASETS.md)); repeat in the report |

## Promised in the Round 1 abstract

Judges have read this. Each item is either built or stated in the report as not done.

| Promise | Status |
|---|---|
| Crying and sigh events from an audio tagger | Tags shown; the crying red flag is off while it is tested |
| Red flags: crying, sudden calm, no response | Sudden calm and no response shown, no lock; crying off. Untuned |
| Separate borrower and collector audio channels | No |
| Training audio with G.711/AMR-NB and noise | Done |
| Baseline against the borrower's first 15–20 seconds | Partly: rules only, not inside the model |
| A third detection path from cue groups (agitation, withdrawal, voice breakdown, sounds) | No |
| Adversarial head against lexical leakage; word probe | No (T8, T26) |
| Recall at a 5% false-alarm rate; clean against 20 and 10 dB noise; gender and age probe | No (T10) |
| False alarms on calm Indian-accented speech (Svarah) | No (T10) |
| Baselines: eGeMAPS, text-only, no adversarial head | Partly: eGeMAPS only |
| Borrowers told AI assists the call; only scores stored | Partly: audio is no longer saved by default; no spoken notice yet |
| Commitment-credibility score (stretch) | No: cut |
| Collector conduct monitoring (stretch) | Partly: a recording check for an angry tone, not tested on real collectors |
| Second Indian language (stretch) | Partly: Hindi, Marathi, Bengali data |

## Team asks beyond the brief

| Ask | Status | Task |
|---|---|---|
| Proper backend API | Done | T11, T12 |
| Docker for the backend | Partly: files written, never built | T20 |
| Ava hears speech and talks back | Done, with fixed lines; tried with synthetic voices only | T21, T23, T24 |
| Crying red flag on | Switched off again: still being tested | T22 |

## Features not built yet

| Feature | Why not | What it needs |
|---|---|---|
| Our GRU retrained on live-cut features (T6–T9) | No datasets or weights on the build laptop | `backend/data/`, `backend/models/`; then `extract_e2v.py --live` and `train_calls.py` |
| Our model under 500 ms on CPU | The GRU was trained on the large encoder. Feature extraction, training and the live engine handle only the large one | New code for the base encoder, then the same data and a training run |
| Default model and five-state turn labels (T9) | Follows retraining | |
| Rule thresholds tuned, false handoffs re-measured with the new rules (T25) | No validation data | The data |
| Locked test run and results table (T10, T27) | No data. The script is ready | The data |
| Arousal and valence live | The emotion2vec+ engines give none; only our GRU does | Our model |
| Matched-text set, annotation agreement (T26) | Needs people to record and label | 2–4 speakers, 2 labellers, written consent |
| Text-only baseline and word probe | Needs transcripts of the evaluation clips and a text model | The data |
| Fairness breakdown | Part of the results table. Age is missing from the splits file | The data; an `age_band` column |
| Final report (T28) | Draft only: results are missing | The results table |
| Demo video, slides, rehearsal (T29) | Human work | |
| Matched pair through the real model (T17) | Needs team recordings | |
| Sales team's lines (T16) | Not received; placeholders are in `voice_lines.json` | The text |
| One latch for scripted calls (T15) | Left on purpose: it would make the scripted calls, our fallback demo, depend on the backend | A decision |
| Join, hand back and resolve on the server (T14) | Belongs with T15 | |
| Docker image built and run | Docker and WSL are not installed here | Admin rights |
| Speech recognition on the GPU | CPU-only torch; takes 2–4 s per turn | CUDA build of torch |
| A real phone line | Out of scope for now; the API takes streamed audio | A telephony provider |
| Free conversation with a language model | Fixed lines by choice | |
| Separate borrower and collector channels, cue-group detection path | Promised in Round 1, not built. Say so in the report | |
| Adversarial head against word leakage | Promised in Round 1, not built | Retraining |
| Skipping sneezes and sniffs, "haan ji" detection | Not measured, or no labels | |
| Spoken notice that an AI assists the call | Not written | A line from the sales team |
| Commitment-credibility score, feedback loop, post-call summary | Cut | |
| Login, database, deployment, mobile layout | Not needed for a demo | |
