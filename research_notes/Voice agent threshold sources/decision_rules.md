# Published backing for the decision-rule thresholds (searched 15 Dec 2026)

Verdicts: SUPPORTED, DIFFERS or NO SOURCE FOUND, per value. "Search summary only" means the page was not opened or did not load, so check it before quoting. "NO SOURCE FOUND" means none in this search, not proof that none exists.

## 1. Lock to a human after 3 of the last 5 one-second readings are distressed or unsure

### Takeaway
NO SOURCE FOUND for "3 of 5". Smoothing a noisy per-frame score and tuning the trigger to a false-alarm rate is standard practice (SUPPORTED as a method); the two numbers are a design choice.

### Cited Findings
- Code: `ALERT_WINDOWS = 5`, `ALERT_NEEDED = 3`, commented as starting values "tuned for patience (14 Dec)". "Bad" means distressed or unsure. Local file `backend/lucent/latch.py`.
- Keyword spotting: the raw posterior sequence is "inherently noisy", is typically smoothed over time, and is then compared with a sensitivity threshold; a short lockout after a trigger stops repeat false alarms. — [López-Espejo et al., Deep Spoken Keyword Spotting: An Overview](https://arxiv.org/pdf/2111.10592)
- Same paper: one deployment criterion is to fix a very small number of false alarms per hour ("e.g., 1") and pick the system with the highest true-positive rate at that point. — [same](https://arxiv.org/pdf/2111.10592)
- Vendor analogue: Amazon Connect Contact Lens rules can run on sentiment "over a trailing window of time". — [AWS admin guide](https://docs.aws.amazon.com/connect/latest/adminguide/build-rules-for-contact-lens.html)
- An AWS tutorial sets a real-time rule to fire after 5 seconds of negative customer sentiment, and says this is for quick testing and "should be modified as required". It is not a default. — [AWS Contact Center blog](https://aws.amazon.com/blogs/contact-center/building-a-real-time-customer-sentiment-email-notification-system-using-contact-lens-for-amazon-connect-amazon-eventbridge-and-amazon-simple-notification-system/)
- Chatbot analogue: LivePerson's auto-escalation counts consecutive fallback messages; its worked example sets the threshold to 3. — [LivePerson docs](https://developers.liveperson.com/conversation-builder-dialogs-auto-escalation-dialogs.html)

### Inferences
- Closest justification: wake-word style tuning. Sweep (M, N, confidence cut) on validation calls; pick the fastest detection that meets a fixed false-handoff target (per calm call or per hour of calm talk).
- Data needed: whole calls with second-level distress labels, ideally real borrower calls, plus enough calm-call hours to estimate the false-alarm rate. Zero false alarms in H hours only bounds the rate at about 3/H per hour (95%, rule of three).
- `docs/JUDGE_QA.md` answers "How did you set the handoff thresholds?" with "pick the threshold on validation calls only". The code comment and another answer in the same file say the latch rules were changed after trying them by voice. The first answer overstates what was done for the values shipped now.

### Gaps
- No paper or vendor document gives an M-of-N rule for emotion-based escalation.

## 2. Under 50% confidence = unsure; 70% calm confidence for 5 seconds in a row before payment pressure

### Takeaway
NO SOURCE FOUND for 50%, 70% or 5 s. Abstaining on low confidence is a published idea (reject option), and confidence cut-offs in vendor tools are configurable values with no common standard.

### Cited Findings
- Code: `MIN_CONFIDENCE = 0.5`, `ESCALATE_CONFIDENCE = 0.7`, `CALM_RUN_FOR_ESCALATION = 5`. Once any second reads distressed, pressure stays off for the rest of the call. Local file `backend/lucent/latch.py`.
- Sridhar and Busso propose speech emotion recognition that abstains on samples below a reliability threshold, trading coverage for accuracy (search summary only). — [Interspeech 2019](https://www.isca-archive.org/interspeech_2019/sridhar19_interspeech.html)
- Rasa's docs show an example intent-confidence fallback threshold of 0.7 and an action-confidence default of 0.4. These are for text intent, not emotion. — [Rasa docs](https://legacy-docs-oss.rasa.com/docs/rasa/fallback-handoff)

### Inferences
- 70% matching a Rasa example is coincidence, not support.
- A softmax "confidence" is not a probability of being right until calibration is measured. Method: calibrate on validation (temperature scaling), report a reliability curve or ECE, then choose each cut from the accuracy-versus-coverage curve. The pressure cut should be set from the rate of "calm" readings on truly distressed seconds.
- With three model classes, a 0.5 cut means "no class holds a majority", which is an easy plain-words explanation but not evidence.
- The one-way "distress once heard, no pressure" rule is stricter than any of the three numbers and needs no threshold argument beyond the regulator anchors in section 11.

### Gaps
- No study of calm-confidence thresholds before a collection or sales action.

## 3. 10 seconds of unusable audio = hand off

### Takeaway
NO SOURCE FOUND. Design choice; the project's own docs already call it untested.

### Cited Findings
- Code: `BAD_AUDIO_LIMIT = 10`, "to be tested". Poor seconds are skipped and block pressure. Local file `backend/lucent/latch.py`; poor audio = clipping or dropouts, `backend/lucent/flags.py`.

### Inferences
- Method: measure the length of bad-audio runs on real telephone calls and pick a limit above, say, the 99th percentile of runs that recover by themselves.
- Data needed: a sample of real call audio with line-fault annotations.

### Gaps
- No vendor or regulator figure for "audio unusable this long, transfer the call" was found.

## 4. 3 s tense before slowing; 20 s then offer restructuring; 20 s more then hand off; 10 calm s to step down; 60 calm s before pressure returns

### Takeaway
NO SOURCE FOUND for any of the five timings. The direction (slow down, then offer forbearance, then a person) is supported by FCA and RBI text, which gives no seconds.

### Cited Findings
- Code: `TENSE_ENTER_S = 3`, `TENSE_STEP_S = 20`, `CALM_RESET_S = 10`, `COOL_DOWN_S = 60`, "Starting values, not tuned on data yet." Local file `backend/lucent/policy.py`.
- FCA lists forbearance examples (e.g. suspending or reducing interest and charges) for customers in or approaching arrears. — [CONC 7.3.5G](https://handbook.fca.org.uk/handbook/conc7/conc7s3)
- RBI requires the bank's policy to include a structured framework for cases of financial distress, with documented pre-escalation engagement (in force 1 Jan 2027). — [RBI/2026-27/223, para 454D](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665)
- The only duration found in CONC 7.3 is in days, not seconds: a "reasonable period" of suspension while a repayment plan is developed is generally thirty days (CONC 7.3.12G). It does not transfer to in-call timing. — [CONC 7.3](https://handbook.fca.org.uk/handbook/conc7/conc7s3)

### Inferences
- The asymmetry (3 s to enter, 10 s to leave) is ordinary hysteresis, explainable as "quick to get gentle, slow to go back".
- Data needed to set properly: real calls with outcomes (complaint, hang-up, promise, escalation) so time-in-tension can be related to outcome, or an A/B test of ladder timings. Simpler first step: have experienced collectors mark on recordings where they would slow down, offer a plan or transfer, and fit the timings to their marks.

### Gaps
- No contact-centre vendor document with in-call de-escalation timers was found.

## 5. Priority customer handed over after 8 tense seconds

### Takeaway
NO SOURCE FOUND. It is also switched off in the code (`HNI_ON = False`), so do not present it as active.

### Cited Findings
- Code: `HNI_TENSE_S = 8`, `HNI_ON = False` ("14 Dec: the HNI rules are kept but switched off"). Local file `backend/lucent/profiles.py`.

### Inferences
- This is a business service-level choice, not a safety or science value; a lender would set it. Faster handoff for high-value customers than for others also needs a fairness defence.

### Gaps
- No vendor figure for priority-segment escalation time.

## 6. Sudden calm: 3+ angry seconds, then 3 calm seconds each 8 dB quieter

### Takeaway
NO SOURCE FOUND for the pattern or the 3 s / 3 s counts. The 8 dB step DIFFERS from the nearest measured figure: real phone speech rated irritated was about 4.3 dB louder than the same setting's neutral speech.

### Cited Findings
- Code: `ANGRY_RUN = 3`, `CALM_RUN = 3`, `DROP_DB = 8.0`; compared with the mean loudness of the angry run; noted and blocks pressure, does not lock. Local file `backend/lucent/flags.py`.
- Real telephone-service speech, within-person comparison: mean intensity 71.77 dB (irritated) vs 67.46 dB (neutral). — [Laukka et al. 2011, Table 4](https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf)
- Amazon Connect rules can trigger on peak loudness in dB (their examples: over 70 dB may indicate excitement or anger); no drop-based rule is described. — [AWS admin guide](https://docs.aws.amazon.com/connect/latest/adminguide/build-rules-for-contact-lens.html)

### Inferences
- 8 dB is roughly double the irritated-to-neutral gap above, so the rule is strict and will rarely fire on mild anger. Stronger anger may differ by more; the comparison is indirect (mild irritation, Swedish, utterance level).
- Phone automatic gain control and the caller moving the handset change level by several dB, so an absolute drop is fragile (engineering judgement, not sourced).
- Method and data: recordings with anger-then-quiet episodes labelled by listeners; measure the drop distribution and choose the cut at a fixed false-flag rate. Such data probably has to be collected.

### Gaps
- Search on "sudden calm" / "cold anger" returned only general blogs; no acoustic study.

## 7. Crying for 2 seconds in a row

### Takeaway
NO SOURCE FOUND for 2 s. Requiring persistence before acting is common sense in detectors, but the number is a design choice.

### Cited Findings
- Code: `CRY_RUN_S = 2`; `CRY_CUT = None` (sound-tagger score is shown only; crying is still being tested). Local file `backend/lucent/pipeline.py`. Project docs say the crying add-on is switched off in the demo (`docs/JUDGE_QA.md`).

### Inferences
- Method: event-level detection evaluation. Sweep score cut and minimum run length on labelled calls; choose by missed crying episodes versus false alarms per hour.
- Data needed: adult crying over telephone audio with onset and offset labels, plus hard negatives (laughter, coughing, child crying, TV).

### Gaps
- Commercial baby monitors and patents mention minimum cry durations, but the page opened did not show the figure quoted by search and they concern infants, so no number is reported here.

## 8. Personal baseline from 6 s; stressed = arousal +0.15 and valence <= 0.05; resigned = arousal -0.15 and 4 dB quieter; 3 s and 5 s averages

### Takeaway
Comparing each speaker with their own neutral speech is SUPPORTED; the 4 dB drop for resignation is SUPPORTED (about 4.1 dB in real phone speech). NO SOURCE FOUND for 6 s, +0.15, -0.15, 0.05, or the 3 s and 5 s averages.

### Cited Findings
- Code: `BASELINE_S = 6` (was 15 until 13 Dec, "replies are too short"), 3 parts of 2 s with the odd one dropped, `STRESS_AROUSAL_UP = 0.15`, `STRESS_VALENCE_MAX = 0.05`, `RESIGN_AROUSAL_DOWN = 0.15`, `RESIGN_DB_DOWN = 4.0`, averages 3 s and 5 s. Local file `backend/lucent/brief_states.py`.
- Real phone speech, within persons: intensity 60.84 dB (resigned) vs 64.93 dB (neutral), N = 15 and 17. — [Laukka et al. 2011](https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf)
- Same study: resigned speech also had lower mean pitch, smaller pitch and intensity variation, and slower speech rate. Automatic 3-class average recall was 62.3% (54.3% with speaker adaptation), humans 57.7%, chance 33%. — [same](https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf)
- Stressed-speech accuracy drops 11–18% without per-speaker normalisation (already cited in project docs; not re-opened). — [SIGDIAL 2010](https://cs.stanford.edu/~ssandeep/reports/SIGDIAL-10.pdf)
- A USC paper treats a few seconds of pre-recorded neutral speech as a reasonable assumption for speaker normalisation; this is an assumption, not a measured minimum (search summary only; exact file not confirmed). — [Busso et al. 2009](https://sail.usc.edu/publications/files/BussoTASLP2009.pdf)

### Inferences
- The 4 dB figure is the best-backed number in the whole rule set, but the source is Swedish, small, and measures whole utterances, not a 5 s average.
- The code's resigned rule uses energy and loudness only. `docs/HOW_IT_WORKS.md` and `docs/JUDGE_QA.md` still describe a 15–20 s baseline, about 10 s duration, and pitch and speech-rate conditions. Those descriptions do not match `brief_states.py`.
- The first 6 s may not be neutral (an already upset caller sets a high "normal"); this is a stated-limit candidate.
- The arousal and valence steps are in the units of one particular regression model, so no outside paper can supply them. Method: on validation calls, take the distribution of each speaker's calm-second deviation from their own baseline and set the step at a chosen false-alarm percentile (e.g. 95th). Data needed: calm and labelled stressed or resigned speech from the same speakers over phone audio. Baseline length: plot false alarms against 3, 6, 10, 15 and 20 s.

### Gaps
- No study found that measures accuracy as a function of baseline length in seconds.

## 9. Speaking speed: 0.8 resigned, 0.85 gentle, 1.0 normal, 1.1 persistent

### Takeaway
Exact multipliers: NO SOURCE FOUND. Slower for calm or gentle has only indirect support; speeding up to 1.1 to be persistent DIFFERS from what was found (collector speed linked to longer delinquency; very fast speakers persuaded less).

### Cited Findings
- Code: calm and cooling 1.0, persistent 1.1, stressed, angry, unsure, offer, check-in and let-finish 0.85, resigned 0.8; seniors x 0.85 with a floor of 0.75. Local files `backend/lucent/matrix.py`, `profiles.py`.
- Debt collection calls, survival analysis: collectors' voices with higher pitch, higher speed, lower loudness (and lower energy entropy) went with longer delinquency. Observational, not an experiment. — [Huang et al. 2022, abstract](https://ideas.repec.org/a/wly/mgtdec/v43y2022i4p1091-1104.html)
- Telephone survey invitations: interviewers at about 3.5 words per second were much more successful than very fast or very slow ones. — [EurekAlert, U-M release](https://www.eurekalert.org/news-releases/530278)
- A systematic review on voice and trust describes a calm voice as slow with steady intonation and an urgent one as faster and variable (search summary only). — [PMC11931160](https://pmc.ncbi.nlm.nih.gov/articles/PMC11931160/)
- Project BETA verbal de-escalation consensus (clinical agitation) advises short sentences, simple vocabulary, time to respond, and repetition. In the text extracted, no speech-rate instruction was found. — [Richmond et al. 2012](https://www.health.mn.gov/facilities/patientsafety/preventionofviolence/docs/verbdeescalagitatedpatientarticle.pdf)

### Inferences
- Present 0.8 to 1.1 as small design steps, not research values. A multiplier means nothing without the voice's base rate; measure Ava-style output in words per second (and per language) and compare with natural conversational rates.
- Consider 1.0 for the persistent tone: firmness can live in the wording, and the evidence does not favour faster.
- Method and data: listening test with several rates per tone, rated for calm, respect and pressure; then an A/B test on call outcomes.

### Gaps
- No controlled experiment found on agent speech rate and de-escalation, and none in Hindi or Indian English.
- A 2026 arXiv robot-voice paper surfaced by search as testing speech rate turned out, on its abstract, to test pitch; not used.

## 10. Commitment credibility points (start 50; +20 calm; -10 stressed; -10 angry; -20 giving up)

### Takeaway
NO SOURCE FOUND for any of the points. The code itself says nothing has checked them against payments; keep it labelled a checklist, not a probability.

### Cited Findings
- Code: `START = 50`, `CALM = 20`, `STRESSED = ANGRY = -10`, `GIVING_UP = -20`, also `HEARD_S = 3`, `CALM_SHARE = 0.8`. Local file `backend/lucent/credibility.py`.
- A US patent describes predicting whether a party will pay from voice features and content of collection calls; a patent is not validation (search summary only). — [US 9779729](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9779729)
- A working paper finds borrowers less likely to keep a repayment promise made to an AI caller than to a human; it does not use borrower voice tone (search summary only). — [AEA 2025 program](https://www.aeaweb.org/conference/2025/program/paper/kAeerTB7)

### Inferences
- Method: a logistic-regression credit-style scorecard on voice features against "promise kept by due date", with calibration checked on held-out borrowers. Data needed: hundreds to thousands of promises with payment outcomes from a lender, plus a fairness check.

### Gaps
- No published study found that predicts promise-to-pay kept from the borrower's voice emotion.

## 11. Regulator anchors for the direction (not the numbers)

### Takeaway
SUPPORTED as direction: FCA requires forbearance, attention to individual circumstances and no pressure; RBI bans harsh and intimidating recovery and tells agents to avoid occasions such as bereavement and medical emergencies. Neither mentions voice emotion detection or any in-call threshold.

### Cited Findings
- RBI/2026-27/223, in force 1 Jan 2027 (commercial banks): contact only 08:00–19:00 unless the borrower expressly asks (454Y(4)); avoid inappropriate occasions such as bereavement in the family and medical emergencies (454Y(6)); no harsh methods, including abusive or threatening language and calls, or false or misleading representations (454Z); policy must cover financial distress with documented pre-escalation engagement (454D). The fetch found no separate "vulnerable borrower" provision. — [RBI notification](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665)
- FCA CONC 7.3.4R: firms must treat customers in or approaching arrears or in default "with forbearance and due consideration". — [CONC 7.3](https://handbook.fca.org.uk/handbook/conc7/conc7s3)
- CONC 7.3.4BR: the firm must take into account individual circumstances it is or should be aware of. — [same](https://handbook.fca.org.uk/handbook/conc7/conc7s3)
- CONC 7.3.10R: a firm must not pressurise a customer, e.g. to pay in one or very few or unreasonably large repayments, or within an unreasonably short period. — [same](https://handbook.fca.org.uk/handbook/conc7/conc7s3)
- CONC 7.3.11R: suspend active pursuit for a reasonable period when the customer or an adviser is developing a repayment plan. — [same](https://handbook.fca.org.uk/handbook/conc7/conc7s3)
- FCA's vulnerable-customer guidance FG21/1 (published 23 Feb 2021) defines vulnerability by susceptibility to harm; CONC 7.3 points firms taking enforcement action to it. — [FG21/1](https://www.fca.org.uk/publication/finalised-guidance/fg21-1.pdf), [CONC 7.3](https://handbook.fca.org.uk/handbook/conc7/conc7s3)

### Inferences
- Safe wording: "Regulators require forbearance and no pressure; our thresholds are our own starting values for deciding from the voice when that applies."
- RBI text covers Indian commercial banks' recovery; check whether the lender type in question (e.g. NBFC) has a parallel direction before claiming it applies. FCA is UK only.

### Gaps
- NBFC-specific 2026 RBI directions were not checked.
- No regulator figure for any timing, confidence or decibel value.
