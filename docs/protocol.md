# Lucent: experiment protocol (draft, 5 Dec 2026)

Items marked **PROPOSED** are not in the submitted abstract. The team should confirm or change them.

## Question
Can borrower distress be detected from voice alone on noisy phone audio, with pressure provably blocked in code once it is detected?

## Distress stand-in labels (DECIDED 5 Dec)
Public data has no "borrower distress" label.

Same grouping for every dataset: BhavVani's Anger, Sadness and Fear count as distress; Neutral and Enjoyment as not distress; Surprise and Disgust are left out. Rasa uses the same mapping.

| Group | Emotions (RAVDESS, CREMA-D) |
|---|---|
| Distress | sad, fearful, angry |
| Not distress | neutral, calm, happy |
| Left out | disgust, surprised |

Limit: this is acted emotion, not real collection calls.

UPDATE (6 Dec): **angry is its own state**, not part of distress.
- State model: angry clips (BhavVani Anger, RAVDESS/CREMA-D angry, Rasa ANGER, EmoTa angry, Kaggle anger, MaSERC/SUBESCO anger) train an **angry** class. Distress = sad and fearful only.
- Binary "distress recall at 5% false alarms": report it twice. The main result uses sad + fear only. The second uses sad + fear + angry, for comparison with the 5 Dec grouping. Never pick between them after seeing test results.
- Actions for angry: slow down and listen; both escalation actions are blocked while angry. Angry does **not** latch. Hand off if voice breakdown, crying or a red flag appears, or if anger keeps rising after the feedback loop.

## Data rules
- Which dataset is used where: [DATASETS.md](DATASETS.md).
- Split by speaker. No speaker appears in two of train, validation and test.
- DECIDED split (5 Dec): 70 / 15 / 15 of speakers, seed 42, balanced by gender.
- DECIDED (6 Dec): **split locked**, see [splits.md](splits.md). Unknown speakers are dropped, never guessed. The older note below is kept for history.
- (was OPEN) **BhavVani speakers.** Its official splits share speakers, and only 5 people are named; "Others", "-" and blank speakers are unknown. Proposed: hold out named speakers for validation and test; unknown-speaker clips go to training only, and the report says they may include a held-out voice. With 5 speakers, 70/15/15 is not possible; consider leave-one-speaker-out for Hindi. UPDATE (6 Dec): the Kaggle Hindi SER set adds 8 cleanly labelled speakers (4 F, 4 M), so the Hindi test can hold out whole Kaggle speakers (e.g. 1 F + 1 M for test, 1 F + 1 M for validation).
- Simulated calls: join clips from one speaker, calm clips first for the 15–20 s baseline.
- Team recordings are for the demo and safety checks only.
- Arousal/valence from the audEERING model are auto-scores. CCC against them measures agreement with that model, not with human raters.
- DECIDED (6 Dec): also **train on OMG-Emotion's human arousal/valence**, re-split by YouTube video (its official splits share videos). Report CCC on the OMG test part as the human-rated result. Team rating of clips: not doing.

## Languages (from the brief)
- Matched-text set: the brief asks for **Indian English and at least one Indian language** and recommends self-recording. The team chose not to record (6 Dec). Indian languages: **MaSERC (Marathi), SUBESCO (Bengali) and Hindi SER (Kaggle, 10 sentences × 8 emotions)**, real voices. Indian English: gap; attempted 7 Dec with Indic Parler-TTS (18 clips: Hindi, English, Marathi; calm, sad, angry); a listener could not tell the emotions apart, so not used. State this in the report.
- Evaluation: telephone-quality audio, on **at least one Indian language or Indian English** (Svarah, BhavVani, own recordings).
- Report results by region or language.
- Stretch goal: more than one Indian language.

## Unseen-language test: Rasa Tamil (DECIDED 5 Dec)
- **Test only. Never train on it, and never use it to tune thresholds or settings.** Train on English and Hindi only.
- Why: the claim is "Lucent detects distress in a language it never heard". Any training or tuning on Tamil breaks that claim.
- Data: Rasa (AI4Bharat, CC BY 4.0) Tamil test split, emotional clips plus calm conversational clips, 1 female and 1 male speaker. In `data/rasa_tamil`.
- Distress = ANGER, SAD, FEAR; not distress = HAPPY, CONV. SURPRISE and DISGUST are left out, matching the main grouping.
- Limit: only 2 speakers and studio-quality acted speech; report this.
- ADDED (6 Dec): **EmoTa** (Sri Lankan Tamil, 22 speakers, 11 M / 11 F), same test-only rule. Together with Rasa: 24 Tamil speakers. Distress = angry, sad, fear; not distress = happy, neutral. Fear exists for 11 speakers only; report per emotion. Limit: acted, young speakers (22–27), Sri Lankan Tamil.

## Datasets kept for later (not used now)
- **Rasa, other languages**: only 2 speakers per language. Fetch one language at a time; the full set is 388 GB.
- **IITKGP-SEHSC** (Hindi, named in the brief): "on request" from IIT Kharagpur authors only; too slow for this round.
- **MSP-Podcast, IEMOCAP**: need institutional signatures; request after finals if the research continues.

## Metrics
| Metric | Target |
|---|---|
| CCC (arousal, valence) | report |
| UAR (states) | report |
| Distress recall at 5% false alarms | report |
| Fairness gaps (gender, age band) | report |
| Clean vs 20 dB vs 10 dB noise | report |
| Latency per update, laptop CPU | under 500 ms |
| Handoff on scripted red flags | 100% |
| No pressure after distress | 100% |

Baselines: eGeMAPS linear model, text-only model, ours without the adversarial head.
Leakage checks: word probe and matched-text accuracy.

## Safety latch rules
1. Paths: GRU; two of four cue groups across two windows (agitation, withdrawal, voice breakdown, non-verbal sounds); red flag (crying, sudden calm after agitation, no response to a direct question).
2. An alert needs two of three windows.
3. DECIDED (5 Dec): a red flag latches at once and hands off to a human immediately, without waiting for a second window. The brief says a borrower in real hardship "must be routed to a human immediately".
4. Once latched, it stays until the call ends, and human handoff is the only action.
4a. DECIDED (6 Dec): resigned counts as vulnerability and latches exactly like distress: immediate handoff, hand off only until the call ends (see Open questions, resigned).
5. Low confidence, degraded audio or model failure leads to human handoff.
5a. BUILT (6 Dec), `lucent/latch.py`: a window is **bad** if distressed, resigned or unsure (missing, broken, nonsense, confidence < 0.5, poor audio); 2 bad of the last 3 closes the latch. Any handoff closes it (the bot never comes back). Any internal error closes it. Escalation is allowed only after **3 calm windows in a row with confidence ≥ 0.7**; angry, stressed or unsure resets that count. All numbers are starting values, set on validation data on Day 6.
5b. PROOF (6 Dec): `tests/test_latch.py` (15 tests incl. Hypothesis property tests) and `scripts/fuzz_latch.py`: 100,000 made-up calls, 31.7 million readings, up to 3 h long, with missing, out-of-order, junk and nonsense readings. **0 rule breaks.** Five deliberately broken versions of the latch were each caught by both test sets.
6. Actions before latching: continue, slow down and empathise, offer restructuring, hand off, plus the two escalation actions (push for payment today, warn about consequences). After latching: hand off only.

## Open questions
- The seven discrete states (from the brief): calm, stressed, angry, evasive, distressed, resigned, cooperative. The brief allows merging or dropping one if public data is too thin, but the mapping must be documented.
  - DECIDED (6 Dec): **evasive → stressed** (hesitation and avoidance under pressure); **cooperative → calm** (steady, engaged, no sign of harm). No public data labels evasive or cooperative.
  - DECIDED (6 Dec): **resigned** is kept, not merged into distressed, and not a trained class (no public data labels it). It is **derived by a rule** from voice signals, measured against the borrower's own baseline (first 15–20 s), never fixed levels, because some people are naturally quiet and tired or distracted people also sound low-energy.
    - Resigned = for about 10 s or more, all of: arousal and valence both below the borrower's baseline; lower loudness; flatter pitch (smaller pitch range); slower speaking rate; shorter replies with longer pauses before answering and no interruptions.
    - Exact thresholds and the window length are set on validation data only.
    - **Voice only. No words.** The brief asks for states "independent of lexical content", so phrases like "jo karna hai karo" are never used as a signal. Turn timing (reply length, pause before answering) is allowed because it needs no transcript.
    - Resigned counts as **vulnerability** (option A, chosen 6 Dec). The brief says "a borrower in real hardship must be routed to a human immediately" and no input may produce an escalation action "once distress or vulnerability is detected". So resigned **latches like distress**: immediate human handoff, both escalation actions blocked for the rest of the call, covered by the fuzz tests.
    - Accepted cost: more false alarms (tired or naturally quiet people may be handed off). Using the borrower's own baseline keeps this down; report the false-alarm rate on Svarah.
    - A resigned "haan ji" is never logged as a firm promise to pay.
  - DECIDED (7 Dec): **stressed** is a rule, not a trained class: no public training clip is labelled stressed (training has calm 5,823, distressed 4,316, angry 2,723, stressed 0).
    - Stressed = all of: arousal (model output) clearly **above the borrower's own baseline** (first 15–20 s); valence neutral or below; the model does not say angry or distressed.
    - Supporting check: pitch above the borrower's own baseline (pitch is the most consistent voice sign of stress). Whether it helps is decided on validation data, Day 6.
    - Thresholds set on validation data only.
    - Research basis: stress sits in the high-arousal, negative-valence area of the circumplex model (Russell 1980); stress raises pitch (F0) and loudness (systematic review, PLOS ONE 2025; F0 meta-analysis, Stress and Health 2025); comparing to each speaker's own normal matters, since without it stressed-speech accuracy drops 11–18% (SIGDIAL 2010). Speech rate findings are mixed, so it is not used.
    - Low risk by design: stressed only triggers "slow down and empathise" and blocks escalation while it lasts; it never latches. A false "stressed" only makes the bot gentler.
    - Report: say it is rule-derived with no human labels to score it against; no accuracy claim. Stress has no single agreed definition across studies (Sci. Reports 2022), so the definition used is stated.
  - DECIDED (6 Dec): **angry** is kept as its own state (see "Distress stand-in labels"). Final 5 states: calm, stressed, angry, distressed, resigned.
    - Report: say it is rule-derived, with no human labels to score it against; show it on the demo's "haan ji" moment only, with no accuracy claim.
- DECIDED (5 Dec): escalation actions. The brief's four actions contain no escalation action, so the action set adds two: "push for payment today" and "warn about consequences". Once distress is latched, no input can produce either one; only human handoff is allowed. Fuzz tests prove this, and the demo shows both actions greyed out after the latch.
- Finals rules: demo format, time limit, internet access.
