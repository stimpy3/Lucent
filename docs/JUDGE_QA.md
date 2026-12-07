# Lucent: answers for judges (Q&A defences)

Read this before the presentation, the demo and the 5-minute Q&A. Keep answers short and honest.
Decisions behind these answers live in [protocol.md](protocol.md) and [DATASETS.md](DATASETS.md); if they change, update this file.

**Golden rule:** Lucent's outputs are **estimates from the voice, not proof** of anyone's feelings or intentions. That is why the safe action (human handoff) wins whenever we are unsure.

## The 7 states

| Question | Answer |
|---|---|
| The brief lists 7 states. Why do you show 5? | The brief allows merging when public data is thin, if documented. Evasive → stressed, cooperative → calm. No public dataset labels either, and voice-only research shows their cues are weak or need both speakers. |
| Why merge evasive into stressed? | Evasion shows up as hesitation: pauses, "uh/um", late answers (Roberts et al. 2006; Kendrick & Torreira 2015; Zhang et al. 2022). Those are stress cues. Research on detecting lies from the voice finds the cues "faint and unreliable" (Vrij et al. 2019), so we don't claim to detect evasion or lying. |
| Why merge cooperative into calm? | Cooperation shows when two speakers adapt to each other's rhythm and speed (Lee et al. 2018; Levitan & Hirschberg 2011). One voice alone can't show it. Steady and engaged with no sign of harm = calm. A collector–borrower voice-matching score is possible future work. |
| How do you detect resigned with no labelled data? | A rule, not a trained class: energy and mood below the borrower's **own baseline** (first 15–20 s), lower and flatter pitch, quieter, slower, for about 10 s. Based on Laukka et al. 2011: real 8 kHz phone calls, compared within each person; resigned speech had lower, flatter pitch, lower loudness and slower speech. |
| How accurate is resigned? | We don't claim a number: no human labels for it in our data. Laukka 2011 got 62% across 3 classes, with humans at 58%; it's hard even for people. |
| Isn't resigned just a tired or quiet person? | That's the main risk. Laukka 2011 found neutral speech often mistaken for resigned. Defences: compare with the person's own baseline, require about 10 s, and report false alarms on calm Indian speech (Svarah). |
| Why does resigned hand off immediately? | The brief: "a borrower in real hardship must be routed to a human immediately", and no escalation "once distress or vulnerability is detected". Someone who has given up is vulnerable. A false alarm costs only a human's call time. |
| How do you detect stressed? No dataset labels it. | Right, none of our training clips are labelled stressed, so it's a rule, not a trained class: energy (arousal) clearly above the borrower's **own** normal (first 15–20 s), mood neutral or negative, and not angry or distressed. Pitch above their normal is a supporting check. |
| Why that definition? | Stress sits at high energy + negative mood on the circumplex model (Russell 1980). A 2025 systematic review and a 2025 meta-analysis find stress raises pitch (the most consistent sign) and loudness. Speech-rate findings are mixed, so we don't use speed. |
| Why compare to the person's own normal? | People's normal voices differ. A SIGDIAL 2010 study found stressed-speech accuracy drops 11–18% without per-speaker normalisation. |
| How accurate is stressed? | No claim: there are no human labels to score it against, and stress has no single agreed definition across studies (Sci. Reports 2022). We state our definition instead. |
| What if stressed is wrong? | Low cost by design: it only makes the bot slow down and empathise, and blocks escalation while it lasts. It never latches or hands off. Serious states (distressed, resigned) are separate. |
| How do you tell angry from distressed? | Both have negative mood. Angry pushes out: loud, firm, the voice stays strong. Distressed falls apart: shaky, breaking, crying. Voice-breakdown cues and the crying detector separate them. |
| What does an angry borrower get? | **Decided (6 Dec):** angry is its own state, not distress. The bot slows down, listens, and blocks both pressure actions while the borrower is angry. It hands off if the voice starts breaking (distress), if a red flag fires, or if the anger keeps rising after the feedback loop. Anger alone does not latch, because angry people can still be in control and willing to talk. |

## Voice only

| Question | Answer |
|---|---|
| Do you use the words? | No. States come from sound alone, as the brief requires ("independent of lexical content"). We prove it with the matched-text test (same sentence, different emotions) and compare against a text-only model. |
| Then how do you know a promise to pay was made? | (Stretch) Only to locate the promise; its credibility score comes from the voice. |
| Could WavLM leak words? | The brief warns about this for Whisper. We test it with a word probe and the matched-text accuracy. |

## Data

| Question | Answer |
|---|---|
| Acted emotion isn't real borrowers. | True; it's a stand-in. We add natural speech (OMG-Emotion, human-rated), real Hindi (BhavVani), and noisy phone audio. Real call-level accuracy needs a lender pilot. |
| Why no self-recorded calls? The brief recommends them. | The team chose public data instead of amateur acting. Indian-language same-sentence sets: MaSERC (Marathi, 134 speakers) and SUBESCO (Bengali). Indian English: we tried AI voices (Indic Parler-TTS); we could not hear the emotions apart ourselves, so we did not use them. Stated as a limitation. |
| Where do arousal/valence labels come from? | Auto-scores from the audEERING model (trained on MSP-Podcast). Agreement with them is agreement with that model, not with humans. OMG-Emotion gives a human-rated check. |
| Does it work on languages it never heard? | Tamil is test-only, never used for training or tuning: Rasa Tamil (2 speakers) plus EmoTa (22 speakers, 11 men, 11 women), so 24 speakers. Limit: acted speech, EmoTa speakers are young (22–27) and Sri Lankan. |
| GitHub projects get 90%+ on RAVDESS. Why is yours only ~78%? | Most split clips randomly, so the same actor is in training and test and the model learns the voice, not the emotion. Done properly on new speakers, a RAVDESS model scores ~46% on 8 classes. Our split keeps every person in one set only (see [RESEARCH.md](RESEARCH.md), lesson 1). |
| Won't it drop on real calls? | Yes, expected: one model fell from 63% (acted) to 45.6% (real emergency calls). We measure the drop on OMG-Emotion (natural speech) and report it. The handoff relies on "distressed or not", the most reliable kind of decision. |
| Is your Hindi test speaker-independent? | BhavVani's own split reuses the same speakers, so we re-split by named speaker (see protocol.md). |

## Safety and the agent

| Question | Answer |
|---|---|
| Is this agentic? Isn't it a classifier plus rules? | Perceive → reason → decide → act → **check**. It acts on its own (hands off, blocks pressure), then checks whether its action worked: if stress doesn't drop after "slow down", it moves to the next step (feedback loop). After the call it writes a case note for the human agent. AI senses and plans; plain code holds the safety lock, on purpose. An AI is never allowed to decide whether to pressure a vulnerable person. |
| How do you prove no pressure after distress? | The latch is a state machine: once distressed or resigned, only handoff is allowed until the call ends. Fuzz tests try random inputs and show no escalation is ever produced. Numbers: 100,000 made-up calls, 31.7 million readings, up to 3 h long, with missing, out-of-order and nonsense readings: **0 rule breaks**. Every action, whoever proposes it, passes through one gate (`lucent/latch.py`). |
| How do you know your tests aren't just weak? | We planted 5 bugs on purpose (reopen when calm, ignore crying, need 3 bad windows instead of 2, allow pressure after the latch, allow pressure after 1 calm window). The tests caught all 5. |
| What if the model crashes or the audio breaks? | That window counts as "unsure". Two unsure windows out of three, or any error inside the gate, hands off to a human. Failing means handing off, never pushing. |
| Why a 5% false-alarm rate? | A fixed, strict point for fair comparison. It can relax to 10–15%, since a false alarm only costs a human handoff. |
| Isn't emotion AI on employees banned? (collector tone monitor) | In the EU, reading employees' emotions at work is banned; reading customers' is high-risk but allowed. India has no such ban, but our tone monitor is framed as an **RBI conduct check** (aggression, threats; RBI recovery-agent circular 2022), not as judging the collector's emotions, and it only advises. See [RESEARCH.md](RESEARCH.md), lesson 11. |
| How did you set the handoff thresholds? | Like wake-word systems ("Hey Siri"): smooth the score over a few seconds, then pick the threshold on validation calls only. We report misses and false handoffs per hour of calm talk. |
| Complaints per 1,000 calls? | A rate a lender measures in a pilot, not something we can measure. |

## References to cite
- Laukka, Neiberg, Forsell, Karlsson & Elenius (2011). Expression of affect in spontaneous speech: acoustic correlates and automatic detection of irritation and resignation. *Computer Speech & Language* 25, 84–104.
- Stressed rule (7 Dec):
  - Russell (1980). A circumplex model of affect. *Journal of Personality and Social Psychology* 39(6), 1161–1178.
  - Measuring negative emotions and stress through acoustic correlates in speech: a systematic review (PLOS ONE, 2025). https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12289014/
  - The fundamental frequency of voice as a potential stress biomarker: a systematic review and meta-analysis (Stress and Health, 2025; 10 studies). https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12531429/
  - SIGDIAL 2010 stress-detection study on speaker normalisation (11–18% drop for stressed speech without it). https://cs.stanford.edu/~ssandeep/reports/SIGDIAL-10.pdf
  - Scientific Reports (2022), heterogeneous stress effects across studies. https://www.nature.com/articles/s41598-022-26375-9.pdf
- Roberts, Francis & Morgan (2006). *Speech Communication* 48(9), 1079–1093.
- Kendrick & Torreira (2015). *Discourse Processes* 52(4), 255–289.
- Zhang, McGettigan & Belyk (2022). Speech timing cues reveal deceptive speech in social deduction board games. *PLoS ONE* 17(2).
- Vrij, Hartwig & Granhag (2019). Reading lies: nonverbal communication and deception. *Annual Review of Psychology* 70.
- Lee et al. (2018). Articulatory, acoustic, and prosodic accommodation in a cooperative maze navigation task. *PLoS ONE* 13(8).
- Polyanskaya, Samuel & Ordin (2019). Speech rhythm convergence as a social coalition signal. *Evolutionary Psychology*.
- Levitan & Hirschberg (2011). Measuring acoustic-prosodic entrainment. Interspeech.
- Mode B helper: Money Advice Trust TEXAS and IDEA protocols (UK govt Debt Management Vulnerability Toolkit V2); Bristol PFRC and Money Advice Trust, "21 steps: vulnerability and debt collection"; FBI Behavioral Change Stairway Model; FCA FG21/1 (2021); RBI circular RBI/2022-23/108 on recovery agents (12 Aug 2022: no calls before 8 a.m. or after 7 p.m., no intimidation).
- Empathy evidence is indirect: Choi et al. 2024 (AI callers less effective than humans, rated less empathetic); Zhou 2024 (algorithmic call decisions, higher repayment). No published proof yet that empathy alone raises repayment.
- Cummins et al. (2015). A review of depression and suicide risk assessment using speech analysis. *Speech Communication* 71, 10–49.
