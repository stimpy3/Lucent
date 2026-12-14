# Lucent: answers for judges, and the research behind them

Read this before the presentation, the demo and the 5-minute Q&A. Keep answers short and honest.
Part 1 is the answers. Part 2 is what others found when building emotion detection, and what Lucent takes from it. Part 3 is every source.
Decisions behind these answers live in [HOW_IT_WORKS.md](HOW_IT_WORKS.md) and [DATASETS.md](DATASETS.md); if they change, update this file.

**Golden rule:** Lucent's outputs are **estimates from the voice, not proof** of anyone's feelings or intentions. That is why the safe action (human handoff) wins whenever we are unsure.

# Part 1: answers

## The 7 states

| Question | Answer |
|---|---|
| The brief lists 7 states. Why do you show 5? | The brief allows merging when public data is thin, if documented. Evasive → stressed, cooperative → calm. No public dataset labels either, and voice-only research shows their cues are weak or need both speakers. |
| Why merge evasive into stressed? | Evasion shows up as hesitation: pauses, "uh/um", late answers (Roberts et al. 2006; Kendrick & Torreira 2015; Zhang et al. 2022). Those are stress cues. Research on detecting lies from the voice finds the cues "faint and unreliable" (Vrij et al. 2019), so we don't claim to detect evasion or lying. |
| Why merge cooperative into calm? | Cooperation shows when two speakers adapt to each other's rhythm and speed (Lee et al. 2018; Levitan & Hirschberg 2011). One voice alone can't show it. Steady and engaged with no sign of harm = calm. A collector–borrower voice-matching score is possible future work. |
| How do you detect resigned with no labelled data? | A rule, not a trained class: energy and mood below the borrower's **own baseline** (first 15–20 s), lower and flatter pitch, quieter, slower, for about 10 s. Based on Laukka et al. 2011: real 8 kHz phone calls, compared within each person; resigned speech had lower, flatter pitch, lower loudness and slower speech. |
| How accurate is resigned? | We don't claim a number: no human labels for it in our data. Laukka 2011 got 62% across 3 classes, with humans at 58%; it's hard even for people. |
| Isn't resigned just a tired or quiet person? | That's the main risk. Laukka 2011 found neutral speech often mistaken for resigned. Defences: compare with the person's own baseline, require about 10 s, and report false alarms on calm Indian speech (Svarah). |
| Why does resigned hand off immediately? | The brief: "a borrower in real hardship must be routed to a human immediately", and no escalation "once distress or vulnerability is detected". Someone who has given up is vulnerable. A false alarm costs only a human's call time. **Update 10 Dec: it does not for now.** Resigned is shown and blocks pressure while it lasts; whether it should lock the call is undecided. Do not claim an immediate handoff for resigned. |
| How do you detect stressed? No dataset labels it. | Right, none of our training clips are labelled stressed, so it's a rule, not a trained class: energy (arousal) clearly above the borrower's **own** normal (first 15–20 s), mood neutral or negative, and not angry or distressed. Pitch above their normal is a supporting check. |
| Why that definition? | Stress sits at high energy + negative mood on the circumplex model (Russell 1980). A 2025 systematic review and a 2025 meta-analysis find stress raises pitch (the most consistent sign) and loudness. Speech-rate findings are mixed, so we don't use speed. |
| Why compare to the person's own normal? | People's normal voices differ. A SIGDIAL 2010 study found stressed-speech accuracy drops 11–18% without per-speaker normalisation. |
| How accurate is stressed? | No claim: there are no human labels to score it against, and stress has no single agreed definition across studies (Sci. Reports 2022). We state our definition instead. |
| What if stressed is wrong? | Low cost by design: it only makes the bot slow down and empathise, and blocks escalation while it lasts. It never latches or hands off. Serious states (distressed, resigned) are separate. (10 Dec: only distressed locks. Resigned is shown and blocks pressure.) |
| How do you tell angry from distressed? | Both have negative mood. Angry pushes out: loud, firm, the voice stays strong. Distressed falls apart: shaky, breaking, crying. Voice-breakdown cues separate them. Crying itself is the model's weak spot (see the next question). |
| What does Lucent get wrong? | Measured, not hidden, mostly on the 12 Dec settings. **Crying:** (the add-on is switched off in the demo while it is tested) the emotion model alone hands off only 29% of calls where the borrower cries; we added a small crying add-on (hand-labelled data, adult vs child crying, a strict cut). On 350 fresh simulated calls it hands off 94% of calls where the borrower cries with no extra false alarms on calm or baby calls. Adult crying in the background (a bonus, not the target) is caught only 30%, below the bar we set before testing (HOW_IT_WORKS.md section 14, 10 Dec night). **Hindi:** calm Hindi speech is often read as distressed (27–29% of seconds). **Quiet, flat sadness** is not caught: we catch audible distress. **Long anger** gives ~23% false handoffs. **Untested:** crying from a TV or radio in the background. |
| What does an angry borrower get? | **Decided (6 Dec):** angry is its own state, not distress. The bot slows down, listens, and blocks both pressure actions while the borrower is angry. It hands off if the voice starts breaking (distress), if a red flag fires, or if the anger keeps rising after the feedback loop. Anger alone does not latch, because angry people can still be in control and willing to talk. |

## Voice only

| Question | Answer |
|---|---|
| Do you use the words? | No. States come from sound alone, as the brief requires ("independent of lexical content"). We prove it with the matched-text test (same sentence, different emotions) and compare against a text-only model. |
| Then how do you know a promise to pay was made? | (Stretch) Only to locate the promise; its credibility score comes from the voice. |
| Could the speech encoder leak words? | The brief warns about this for Whisper. We test it with a word probe and the matched-text accuracy. |

| Your agent uses a language model. Doesn't that use the words? (13 Dec, `demo/soumil`) | Only to write Ava's reply and to sort the call into a ticket. The scores, the tone and the voice's handoff come from sound alone; words can only add a handoff (asking to stop, refusing the latest date). A test runs the same audio with recognition off and with different words, and every decision is identical. |
| What if the borrower says "let me talk to a person"? (13 Dec) | Ava offers a ticket: someone from the team will call by tomorrow evening. Words never cause a live handoff, so there is also a button for one. Lucent itself hands off on the voice. |
| Your tickets come from the words. So do the words decide after all? (13 Dec) | Not the scores, the tone or pressure: the files that decide cannot import the ones that see words, and a test checks that. Words can only add caution: asking to stop, or refusing the latest date, sends the call to a person (Sarvam Ava). Once the voice locks a call no ticket can be agreed. |
| What if Ava misunderstands what the borrower wants? (13 Dec) | She reads it back and saves nothing without a yes. On 40 sentences we wrote ourselves, the small model named the right type for 33, and every date was right (12 of 12). Real speech will be worse. |
| What about a vulnerable borrower? (13 Dec) | A call can be marked vulnerable before it starts, and then neither pressure action ever opens, however calm the voice. She is not asked for a pay day and no latest date is offered. Who marks a borrower is the lender's job; we do not detect it. |
| When may Ava call back? (13 Dec) | The times we pick are between 08:00 and 19:00. A time the borrower asks for is kept. RBI's direction for commercial banks of 6 Aug 2026, in force from 1 Jan 2027, allows contact only between 08:00 and 19:00 unless the borrower expressly asks ([RBI/2026-27/223](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665), para 454Y). The demo does not really call back. |

## Data

| Question | Answer |
|---|---|
| Acted emotion isn't real borrowers. | True; it's a stand-in. We add natural speech (OMG-Emotion, human-rated), real Hindi (BhavVani), and noisy phone audio. Real call-level accuracy needs a lender pilot. |
| Why no self-recorded calls? The brief recommends them. | The team chose public data instead of amateur acting. Indian-language same-sentence sets: MaSERC (Marathi, 134 speakers) and SUBESCO (Bengali). Indian English: we tried AI voices (Indic Parler-TTS); we could not hear the emotions apart ourselves, so we did not use them. Stated as a limitation. |
| Where do arousal/valence labels come from? | Auto-scores from the audEERING model (trained on MSP-Podcast). Agreement with them is agreement with that model, not with humans. OMG-Emotion gives a human-rated check. |
| Does it work on languages it never heard? | Tamil is test-only, never used for training or tuning: Rasa Tamil (2 speakers) plus EmoTa (22 speakers, 11 men, 11 women), so 24 speakers. Limit: acted speech, EmoTa speakers are young (22–27) and Sri Lankan. |
| GitHub projects get 90%+ on RAVDESS. Why is yours only ~78%? | Most split clips randomly, so the same actor is in training and test and the model learns the voice, not the emotion. Done properly on new speakers, a RAVDESS model scores ~46% on 8 classes. Our split keeps every person in one set only (lesson 1 below). |
| Won't it drop on real calls? | Yes, expected: one model fell from 63% (acted) to 45.6% (real emergency calls). We measure the drop on OMG-Emotion (natural speech) and report it. The handoff relies on "distressed or not", the most reliable kind of decision. |
| Is your Hindi test speaker-independent? | BhavVani's own split reuses the same speakers, so we re-split by named speaker (DATASETS.md section 4). |
| Why not just use eGeMAPS, the classic features? | It's our baseline. WavLM should beat it, especially in noise; eGeMAPS loses less as noise rises (lesson 7). Nobody has published the comparison on phone codecs, so ours is new. |

## Safety and the agent

| Question | Answer |
|---|---|
| Is this agentic? Isn't it a classifier plus rules? | Perceive → reason → decide → act → **check**. It acts on its own (hands off, blocks pressure), then checks whether its action worked: if stress doesn't drop after "slow down", it moves to the next step (feedback loop). After the call it writes a case note for the human agent. AI senses and plans; plain code holds the safety lock, on purpose. An AI is never allowed to decide whether to pressure a vulnerable person. |
| How do you prove no pressure after distress? | Every action passes through one gate (`lucent/latch.py`). Once one reading is distressed, pressure is off for the rest of the call; 3 distressed or unsure seconds of the last 5 lock it to a person for good. A test walks every state the latch can reach against every kind of input, so it holds for calls of any length (14 Dec). Limit: it covers distress the model hears. Hardship said calmly is not detected. |
| Can the language model ignore the lock? (13 Dec) | No. Once locked it is never asked again, and a sentence it was still writing is thrown away. Before a lock it can word things badly: it is a small model, and its instruction not to push is not a guarantee. |
| Can a model make Ava take a step you did not design? (13 Dec) | No. Her turn is a graph (`lucent/flow.py`): each box lists the only boxes it may go to, a test lists every edge, and there is no box for a handoff. The model names the ticket type, which decides which of those edges is taken, so it can pick the wrong one of them; that is why nothing is saved without a yes. It cannot add a step, set a date or touch the latch. |
| Does she bargain with the borrower? (13 Dec) | She offers one thing: the lender's latest pay date, a fixed line, once, and only while the voice allows carrying on. No amount, waiver or deadline is ever worded by a model. The 10 days is our demo setting, not a lender's rule. |
| Does the agent treat everyone the same? (13 Dec) | No. The matrix also reads the borrower's stored profile, never the words: a senior is spoken to more slowly; after two broken promises she is firmer once pressure is allowed, with a nearer latest date; a vulnerable borrower is never pressured. A priority-customer rule exists and is switched off. |
| Is it fair to treat people by age and history? (13 Dec) | It is a choice a lender has to defend, and we show it on screen. No profile opens pressure earlier or locks later than the default, so nobody gets less protection for it. |
| Are your test numbers for the system you just showed? (14 Dec) | No, and we say so. They are for the 12 Dec settings. Since then the lock, the distressed weighting and pressure rules changed after trying them by voice. The test set was already used, so we did not run it again ([RESULTS.md](RESULTS.md)). |
| She calmly says her husband died. What happens? (14 Dec) | The voice reads calm, so it is not detected and Ava may still ask for a date. It is a limit of deciding from the voice alone. A lender would let words add caution, never remove it. |
| Can a profile loosen the safety lock? (13 Dec) | No. It can slow the voice, change wording, or ask for a person, which the latch always allows. A test runs 300 random calls and checks no profile gets pressure or keeps a call open where no profile would not. |
| What happens when the line is bad? | Short bad patches are skipped, like silence, and no pressure is allowed meanwhile. About 10 seconds of it in a row hands the call to a person. The 10 seconds is a starting value we have not tested. |
| You detect resigned, sudden calm and silence: why not hand off? | The rules are untuned and a wrong handoff has a cost. Today they are shown and stop pressure; whether they should lock is still open, and we say so. |
| How do you know your tests aren't just weak? | We planted 5 bugs on purpose (reopen when calm, ignore crying, need 3 bad windows instead of 2, allow pressure after the latch, allow pressure after 1 calm window). The tests caught all 5. |
| What if the model crashes or the audio breaks? | That window counts as "unsure". Three unsure windows out of five, or any error inside the gate, hands off to a human. Failing means handing off, never pushing. |
| Why a 5% false-alarm rate? | For single clips: a fixed, strict point for fair comparison. For whole calls the target is ~10% of calm calls handed off (12.5% at most) while catching ≥ 95% of audible distress (decided 8 Dec); a false handoff only costs a human's time, a miss costs harm. |
| Isn't emotion AI on employees banned? (collector tone monitor) | In the EU, reading employees' emotions at work is banned; reading customers' is high-risk but allowed. India has no such ban, but our tone monitor is framed as an **RBI conduct check** (aggression, threats; RBI recovery-agent circular 2022), not as judging the collector's emotions, and it only advises. See lesson 11 below. |
| How did you set the handoff thresholds? | Like wake-word systems ("Hey Siri"): smooth the score over a few seconds, then pick the threshold on validation calls only. We report misses and false handoffs per hour of calm talk. |
| What about a borrower who is suffering but sounds calm? | Lucent detects distress that can be **heard**, not what someone feels inside. In CREMA-D, listeners heard 56% of the clips acted as sad/fear as neutral (the dataset's own voice-only votes). If people can't hear it, a voice-only system can't reliably either, and forcing it to try makes it flag calm borrowers. Two catches remain: a borrower who goes quieter and flatter than their own start triggers the resigned rule (pressure blocked, no handoff today), and repeated unsure readings hand off. Truly hidden distress is a stated limit. |
| Can the borrower interrupt the bot? What does it tell you? | Yes: speaking over an ordinary line stops her (the recording notice, handoff and goodbye play through). Two talk-overs in a minute make her slower, let them finish and stop asking for money. We do not claim interrupting means anger: it only ever makes her gentler, never hands off and never changes the voice scores. It is judged by timing, not words, and its values are untuned. |
| What if someone else is talking, or a TV or baby is crying in the background? | Not handled yet; a stated limit. Research (10 Dec, sources in Part 3 "Background speech"): background speech badly hurts emotion recognition (Mi et al. 2024: 71.6% → 46.0% UA; extracting the main speaker first brings it back to 68.3%), but cleaning the audio also damages the main voice (ICASSP 2022 DNS: no team improved the main talker's quality, word accuracy 2% worse than unfiltered), and voice matching breaks on emotional speech (Švec et al. 2022: speaker check error 2.4% → 11.1% calm vs angry). So our planned direction is to never change the audio, only decide which seconds count (the "personal VAD" idea: Ding et al. 2020), and never let that block a handoff. Crying (11 Dec): a baby or child crying in the background is ignored by our crying add-on (no extra hand-offs on 100 simulated baby calls); an adult crying, even in the background, counts as distress. Other talkers and TV/radio audio are still untested. |
| Complaints per 1,000 calls? | A rate a lender measures in a pilot, not something we can measure. |

# Part 2: what others found, and what Lucent takes from it

Research done 7 Dec 2026 (web search of papers, benchmarks, GitHub, vendors, law). Numbers are as the sources report them; check the paper before quoting one on a slide.

## The 12 lessons, short

| # | What others found | What it means for Lucent | Status |
|---|---|---|---|
| 1 | Many GitHub/student projects report 90%+ on RAVDESS because they **split randomly**, so the same actor is in train and test and the model learns the voice, not the emotion. Done properly (new speakers), a RAVDESS model scored 46% on 8 classes. | Our split keeps every person in one set only, so 0.78 is the honest kind of number. Say this to judges: "our number is lower than GitHub projects because we don't cheat." | ✅ done |
| 2 | Models trained on **acted** speech drop a lot on **real** speech. Same model: 63% on acted (IEMOCAP) vs 45.6% on real emergency calls (4 classes). | Expect a drop on OMG-Emotion (real speech) on 11 Dec. Present it as a known gap, not a surprise. | plan |
| 3 | On real, natural speech the best 2024 challenge system scored only ~36% (8 classes, MSP-Podcast). **Coarse tasks** (upset vs not) work much better than fine labels. | Our choice of 3 trained states + rules is right. The handoff depends on "distressed or not", the most reliable kind of decision. | ✅ fits |
| 4 | Wake-word systems ("Hey Siri") face our exact problem: a jumpy score that must fire rarely and correctly. They **smooth scores over a window, then threshold**, and tune to a **fixed false-alarm rate** (e.g. 1 per hour), then report misses at that rate. | Use the same recipe. Also report **false handoffs per hour of calm talk**, a number a lender understands. | Day 4 |
| 5 | **Personal baseline** helps: normalising by each speaker's own neutral speech raised accuracy 69.8% → 72.8% (Rahman & Busso 2012); per-speaker adaptation gave up to 13.5% relative gain on mood (Sridhar & Busso). | Supports the first 15–20 s baseline and the stressed rule. | Day 4 |
| 6 | Transformer models (like WavLM) are **fair across men vs women but not across individual speakers**: some people are always read wrong (Wagner et al. 2023). | In the locked test, report the spread per person, not only the average. We tested a personal baseline (8 Dec): it did not cut false handoffs, because who is speaking explains only ~4% of feature differences; a few people's calm voices still read as distressed. We report that openly. | Day 7 |
| 7 | WavLM beats hand-made features (eGeMAPS) in noise (53% vs 44% at 5 dB in one benchmark), but eGeMAPS **drops less** when noise is added. | Our eGeMAPS baseline should show the same: lower score, flatter noise curve. If WavLM doesn't win, something is wrong. | Day 4 |
| 8 | Models secretly use **the words**: part of their mood (valence) accuracy comes from what is said, not how (Wagner 2023; Derington et al.). | Our matched-text pair (same sentence, different voice) is exactly the test for this shortcut. A strong demo point. | Day 6 |
| 9 | **Humans disagree** on emotion: one 2025 benchmark found very low agreement between raters (Cronbach's α 0.14) on fine-grained labels. | Never claim "detects emotion like a human"; claim "flags likely distress, a human decides". The handoff design already does this. | ✅ fits |
| 10 | Real deployments exist but evidence is thin: a crisis-hotline study (164 real calls, 8 kHz phone audio) reached 75% accuracy on high vs low risk; an addiction-helpline prototype; Cogito (call centres) publishes only company-reported results. Vendors selling "vulnerability detection" for debt collection show no independent accuracy. | Our honest evaluation (locked test, false alarms, missed targets) is itself a differentiator vs vendors. | ✅ fits |
| 11 | **Law (EU AI Act):** reading **customers'** emotions in a call centre is "high-risk" (allowed, heavily regulated). Reading **employees'** emotions at work is **banned** in the EU (except medical/safety). | Our **collector tone monitor** reads the employee's voice. In India there's no such ban (check the DPDP Act 2023), but frame it as checking **RBI conduct rules** (no aggression, no threats), not the collector's emotions, and keep it advisory. | ✅ in Part 1 |
| 12 | Strong ready-made alternatives exist: **emotion2vec** (emotion-specific pretraining, beats general models with just a linear layer), the audEERING model we already use, SpeechBrain recipes. | No time to switch now. Mention it as future work: "swap WavLM for emotion2vec". | note only |

## What other projects usually get wrong (and we avoid)

| Common mistake | Ours |
|---|---|
| Random split (speaker leakage) | Speaker split, test set locked (DATASETS.md section 4) |
| Only clean studio audio | Phone codecs + noise copies (`scripts/phone_sim.py`) |
| Report accuracy only | UAR, per-class recall, flips/min, false handoffs, delay |
| Tune on the test set | Validation only; test opened once on 11 Dec |
| One clip = one answer | Live, second-by-second over a whole call, with a latch |
| One run, best seed | 3 seeds per setting (HOW_IT_WORKS.md section 14) |
| No safety story | Latch in code, fuzz-tested (100,000 calls, 0 rule breaks) |

## What we could not find

- **Forum discussions** (Reddit etc.): the searches returned no useful threads, only papers and vendor blogs. Practitioner view in the papers: the hard part is real, noisy audio, not the model.
- **A study of emotion detection on Indian debt-collection calls**: none found. Closest: Hindi SER (BhavVani paper, ~8% gain on unseen speakers with their model), cross-corpus Indian languages (Hindi 58.8%, Telugu 69.8%, Kannada 45.5%).
- **eGeMAPS vs WavLM on phone codecs specifically**: none found; our own comparison will be new.
- **Background speech vs a borrower crying on a phone call, in an Indian language**: none found (searched 10 Dec). Papers test clean English, simulated mixes. Single-microphone distance ("is the voice close?") only works in simulated rooms (MAE 1.29 m vs 2.49 m for guessing, arXiv 2605.07694).

# Part 3: sources

## Papers to cite for our decisions
- Live mic and acted → real gap (9 Dec):
  - emotion2vec / emotion2vec+ (Ma et al., arXiv:2312.15185). https://huggingface.co/emotion2vec/emotion2vec_plus_large ; licence: https://github.com/modelscope/FunASR/blob/main/MODEL_LICENSE
  - Domain mismatch and data augmentation in SER (Microsoft, 2024). https://www.microsoft.com/en-us/research/wp-content/uploads/2024/09/SMM2024_domain_mismatch_speech_emotion_SER.pdf
  - Domain mismatch in SER, ~60 min of in-domain data nearly closes the gap (IberSpeech 2024). https://www.isca-archive.org/iberspeech_2024/pastor24_iberspeech.pdf
  - Room echo + noise augmentation reduce the drop on robot hardware (Lakomkin et al., 2018). https://arxiv.org/pdf/1804.02173
  - Echo is the hardest condition to fix with augmentation (Jaiswal & Mower Provost). https://arxiv.org/pdf/2104.08806
  - Domain adversarial adaptation for emotion (Abdelwahab & Busso). https://arxiv.org/pdf/1804.07690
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

## Research links (Part 2)

Real-world / calls
- Deschamps-Berger et al. 2021, real emergency calls (CEMO): https://arxiv.org/abs/2110.14957
- Addiction helpline real-time SER (ACM): https://dl.acm.org/doi/full/10.1145/3777490.3777495
- Negative emotion in customer support (WASSA 2026): https://aclanthology.org/2026.wassa-1.19.pdf
- Crisis hotline suicide risk from voice (JMIR 2025): https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12038290/
- Acted vs natural, anger in customer calls (RANLP 2025): https://aclanthology.org/2025.ranlp-1.61
- Cross-corpus study (Milner et al. 2022): https://arxiv.org/abs/2207.02104
- Cogito (company-reported): https://news.mit.edu/2016/startup-cogito-voice-analytics-call-centers-ptsd-0120 , https://www.technologyreview.com/2017/01/31/154294/socially-sensitive-ai-software-coaches-call-center-workers/

Benchmarks and models
- EmoBox (32 datasets, 14 languages): https://arxiv.org/abs/2406.07162 , https://github.com/emo-box/EmoBox
- EMO-SUPERB: https://arxiv.org/abs/2402.13018
- Odyssey 2024 challenge (natural speech): https://www.isca-archive.org/odyssey_2024/goncalves24_odyssey.html , 1st place: https://arxiv.org/html/2405.20064v1
- Wagner et al. 2023, transformers, valence, fairness (audEERING model): https://arxiv.org/abs/2203.07378
- emotion2vec: https://arxiv.org/abs/2312.15185 (code: github.com/ddlBoJack/emotion2vec)
- MERBench (noise, eGeMAPS vs WavLM): https://arxiv.org/pdf/2401.03429
- SpeechBrain IEMOCAP model: https://huggingface.co/speechbrain/emotion-recognition-wav2vec2-IEMOCAP
- EmoNet-Voice (rater agreement): https://arxiv.org/pdf/2506.09827

Pitfalls and testing
- Speaker leakage / what models learn: https://arxiv.org/pdf/2610.33952 , https://neurips.cc/virtual/2026/180626
- Honest RAVDESS model (46%, unseen speakers): https://huggingface.co/srinathlaka/speech-emotion-recognition
- Testing correctness, fairness, robustness (Derington et al.): https://arxiv.org/abs/2312.06270

Personal baseline
- Speaker normalisation for SSL SER: https://arxiv.org/abs/2202.01252
- Rahman & Busso 2012: https://msp.utdallas.edu/publications/Rahman_2012.pdf

Smoothing and false alarms
- Keyword spotting overview: https://arxiv.org/pdf/2111.10592
- Max-pooling LSTM KWS (smoothing window, lockout): https://arxiv.org/pdf/1705.02411
- Kalman smoothing for SER (2026): https://arxiv.org/abs/2601.18908

Hindi / Indian
- BhavVani / CAMuLeNet: https://arxiv.org/abs/2406.08931
- Cross-corpus Indian SER (IIETA 2024): https://iieta.org/journals/ria/paper/10.18280/ria.380318

Law
- EU AI Act, workplace emotion recognition ban: https://fpf.org/blog/red-lines-under-eu- , https://cms.law/en/gbr/legal-updates/eu-commission-issues-guidelines-on-prohibited-ai-practices-part-ii
- Customer emotion AI is high-risk (dates disputed between sources; check the official text): https://www.cxtoday.com/contact-center/contact-center-emotion-ai-eu-rules/

Background speech and the main speaker (searched 10 Dec)
- Personal VAD, Ding et al. 2020 (frame-level "target speaker / other speaker / no speech", 130 KB; target-speech AP 0.93–0.97 vs 0.78–0.89 for voice-ID + VAD; simulated LibriSpeech): https://arxiv.org/abs/1908.04284
- Personal VAD 2.0, Ding et al. 2022 (1 MB, streaming, real voice queries; judged by WER 12.4% vs 17.9%): https://arxiv.org/abs/2204.03793
- Švec et al. 2022, emotions vs target speech extraction (voice match breaks on emotional speech: x-vector EER 2.4% → 11.1% calm vs angry; extraction loses ~3 dB on fearful speech): https://arxiv.org/abs/2208.07091
- Mi et al. 2024, SER with target speaker extraction (IEMOCAP UA: clean 71.6%, with background speaker 46.0%, extraction first 68.3%; weak when the background speaker is the same gender): https://arxiv.org/abs/2409.19585
- VoiceFilter-Lite, Wang et al. 2020 (2.2 MB, live; WER with background speaker 77.9% → 23.5–30.6%; plain training hurt clean speech, so a cautious loss was used): https://arxiv.org/abs/2009.04323
- ICASSP 2022 DNS Challenge, personalized track (real recordings, 70% smartphones; no team improved the main talker's quality, word accuracy 2% worse than unfiltered): https://arxiv.org/abs/2202.13288
- Personalized speech enhancement without a separate speaker model, 2024 (1.0–2.7% of main-speaker frames wrongly cut; background turned down ~33 dB): https://arxiv.org/abs/2406.09928
- Single-channel speaker distance, 2026 (simulated rooms only; MAE 1.29 m vs 2.49 m random): https://arxiv.org/abs/2605.07694
- Device-directed utterance detection, Mallidi et al. 2018 (real far-field, 250 h; background vs directed speech EER: sound only 10.9%, with ASR features 5.2%): https://arxiv.org/abs/1808.02504
- Overview: Neural Target Speech Extraction, Zmolikova et al. 2023: https://arxiv.org/abs/2301.13341
