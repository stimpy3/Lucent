# Deliverables

What we owe the finals (15–18 Dec 2026), from the [problem statement](Perfios_Problem_Statement.pdf) and what we promised in our [Round 1 abstract](Team_ReBased_Lucent_Round1.pdf). Status on 10 Dec. Task numbers are from [PLAN.md](PLAN.md).

**Done** = works today. **Partly** = something works, not all of it. **No** = not built.

## Submissions

| Deliverable | Rule | Status | Task |
|---|---|---|---|
| Code repository with README | Setup, how to run the demo, **how to reproduce every reported number** | Partly: no single command reproduces the results | T10, T27 |
| Technical report | 6 pages at most: framing, assumptions, data, approach, every metric, limitations, ethics | No | T28 |
| Results summary table | One row per metric: value, test set, baseline. "not attempted" where skipped | No | T10 |
| Demo video | 3 minutes at most, backup for the live demo | No | T29 |
| Presentation | 20 minutes with live demo, 5 minutes of questions | No | T29 |

## Live demo

| Deliverable | Status | Task |
|---|---|---|
| Play or stream at least one call | Done | |
| Include one matched-text pair, through the real model | No: scripted takes only | T17 |
| Affect track, alerts and recommended action updating live | Partly: arousal and valence need our trained model | T6–T9 |
| Ethics and fairness note on how distress leads to handoff in code | Done, to be refreshed | T19 |

## Minimum Viable

| Requirement | Status | Task |
|---|---|---|
| File or microphone in; arousal/valence track and a state per turn | Partly: needs our trained model on the demo laptop | T6–T9 |
| Distress alert, human handoff, the four actions | Done | |
| CCC and UAR on a speaker-independent held-out set | No: test split never run | T10 |
| Content-invariance test | No | T26, T10 |
| Fairness breakdown | No for the current model | T10 |

## Success metrics

| Metric | Today | Task |
|---|---|---|
| CCC for arousal and valence, held-out | not attempted | T10 |
| UAR for states, held-out | validation only | T10 |
| Content-invariance against a text-only model | not attempted | T26 |
| PTP-kept power over transcript-only (stretch) | not attempted | cut |
| Distress recall at a stated false-alarm rate | validation only, before the 10 Dec changes | T10 |
| Fairness gaps: gender, age band, region | not attempted | T10 |
| Latency per update under 500 ms on a laptop CPU | 702 ms with our best model; the smaller encoder alone takes about 240 ms | T6 |

## Rules from the brief

| Rule | Status |
|---|---|
| No input can produce an escalation once distress or vulnerability is detected, shown in code | Done (`latch.py`, fuzz test) |
| Update at least once a second | Done |
| Telephone-quality audio | Done (G.711). AMR-NB needs ffmpeg |
| At least one Indian language or Indian English | Partly: not yet reported on held-out data |
| At least one simple baseline | Partly: eGeMAPS on validation only |
| Annotation protocol and inter-annotator agreement for self-labelled data | No: applies once we record the matched set (T26) |
| Cite every dataset and respect its licence | Done ([DATA.md](DATA.md)); repeat in the report |

## Promised in the Round 1 abstract

Judges have read this. Each item is either built or stated in the report as not done.

| Promise | Status |
|---|---|
| Crying and sigh events from an audio tagger | Partly: tagger built, crying flag off (T22) |
| Red flags: crying, sudden calm, no response | Partly: crying off |
| Separate borrower and collector audio channels | No |
| Training audio with G.711/AMR-NB and noise | Done |
| Baseline against the borrower's first 15–20 seconds | Partly: rules only, not inside the model |
| A third detection path from cue groups (agitation, withdrawal, voice breakdown, sounds) | No |
| Adversarial head against lexical leakage; word probe | No (T8, T26) |
| Recall at a 5% false-alarm rate; clean against 20 and 10 dB noise; gender and age probe | No (T10) |
| False alarms on calm Indian-accented speech (Svarah) | No (T10) |
| Baselines: eGeMAPS, text-only, no adversarial head | Partly: eGeMAPS only |
| Borrowers told AI assists the call; only scores stored | Partly: runs save audio by default (T12) |
| Commitment-credibility score (stretch) | No: cut |
| Collector conduct monitoring (stretch) | No: scripted (T18) |
| Second Indian language (stretch) | Partly: Hindi, Marathi, Bengali data |

## Team asks beyond the brief

| Ask | Status | Task |
|---|---|---|
| Proper backend API | No | T11–T15 |
| Docker for the backend | No | T20 |
| Ava hears speech and talks back | No: fixed lines played by button | T16, T21, T23, T24 |
| Crying red flag on | No | T22 |
