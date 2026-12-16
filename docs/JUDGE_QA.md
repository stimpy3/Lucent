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
| How do you detect resigned with no labelled data? | A rule, not a trained class: over the last 5 speaking seconds, energy at least 0.15 below and speech at least 4 dB quieter than the borrower's **own** normal (first 6 speaking seconds), while the model says calm. Laukka et al. 2011 (real 8 kHz phone calls, compared within each person) found resigned speech lower in loudness, about 4 dB. They also found lower, flatter pitch and slower speech; our rule does not use those. |
| How accurate is resigned? | We don't claim a number: no human labels for it in our data. Laukka 2011 got 62% across 3 classes, with humans at 58%; it's hard even for people. |
| Isn't resigned just a tired or quiet person? | That's the main risk. Laukka 2011 found neutral speech often mistaken for resigned. Defences: compare with the person's own normal, require both lower energy and quieter speech over 5 seconds, and only block pressure (no handoff). Its false-alarm rate is not measured. |
| Why does resigned hand off immediately? | The brief: "a borrower in real hardship must be routed to a human immediately", and no escalation "once distress or vulnerability is detected". Someone who has given up is vulnerable. A false alarm costs only a human's call time. **Update 10 Dec: it does not for now.** Resigned is shown and blocks pressure while it lasts; whether it should lock the call is undecided. Do not claim an immediate handoff for resigned. |
| How do you detect stressed? No dataset labels it. | Right, none of our training clips are labelled stressed, so it's a rule, not a trained class: over the last 3 speaking seconds, energy (arousal) at least 0.15 above the borrower's **own** normal (first 6 speaking seconds) and mood neutral or negative, while the model says calm. These two steps are untuned. |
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
| Does Ava ever mention consequences? (15 Dec) | Once, in fixed words, after a second refusal: a missed instalment can mean late charges and can affect the credit score. Only to a calm voice the latch has cleared for pressure, and never after distress. The reply model still cannot say it. A lender must check the words against its own terms |
| Will she note a promise from an angry borrower? (15 Dec) | Yes, if they offer it themselves: it is read back and noted only on their yes. A resigned one is marked "possibly resigned" for a person to check. Never from a distressed voice, and an upset voice is still not asked for a day or offered a later one |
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
| How do you prove no pressure after distress? | Every action passes through one gate (`lucent/latch.py`). Once one reading is distressed, pressure is off for the rest of the call; 3 clearly distressed seconds (70% or more, or unsure but leaning distressed) of the last 5 lock it to a person for good. A test walks every state the latch can reach against every kind of input, so it holds for calls of any length (14 Dec). Limit: it covers distress the model hears. Hardship said calmly is not detected. |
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
| How did you set the handoff thresholds? | We swept latch settings on validation calls for an earlier model. We later changed them (3 of 5, 5 calm seconds, distressed weight 0.7) after trying them by voice. On 15 Dec we added a 70% bar for the lock, chosen on 50 test tapes we built from public clips: a development set, so its counts are not an unseen test. Smoothing a noisy score before thresholding is standard in wake-word systems. |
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
| 5 | **Personal baseline** helps: normalising by each speaker's own neutral speech raised accuracy 69.8% → 72.8% (Rahman & Busso 2012); per-speaker adaptation gave up to 13.5% relative gain on mood (Sridhar & Busso). | Supports the personal baseline (ours is 6 speaking seconds) and the stressed rule. | Day 4 |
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

# Part 2b: where each number comes from (15 Dec)

Only the 1 s update and the 500 ms limit are **taken from** a source (the official brief). For the rest: **Consistent** = a published source or default matches, not that we copied it; **Differs** = sources point elsewhere; **No source** = none found in this search; **Own data** = our records show how it was chosen; **Not searched** = make no claim. Most decision thresholds are our own untuned starting values.

**One answer for a judge:** "The update rate and latency come from the brief. Our turn-taking and audio values are consistent with published defaults where we could find them. The decision thresholds are our own starting values, and here is how we would set them with real calls."

| Value | Where in code | Verdict | Best source | Safe line for a judge |
|---|---|---|---|---|
| **Barge-in and turns** | | | | |
| Barge-in level: RMS 900 (about -31 dBFS); browser 0.027 | [barge.py:8](../backend/phone/barge.py), [mic.ts:95](../frontend/src/lib/dev/mic.ts) | Differs slightly | One open-source agent: [1000–3000, or 200–1200 for local playback](https://raw.githubusercontent.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk/main/docs/Configuration-Reference.md) | "Our own starting level, not tuned. No standard sets one." |
| Barge-in duration: 0.3 s | same | Consistent with the range; no default of exactly 0.3 s found | [Vapi 0.2 s](https://docs.vapi.ai/api-reference/assistants/create), [LiveKit 0.5 s](https://docs.livekit.io/reference/agents/turn-handling-options/) | "It sits inside published defaults of 0.2 to 0.5 s." |
| Pre-roll: 0.5 s buffer (about 0.2 s before speech starts) | [use-dev-session.ts:15](../frontend/src/lib/dev/use-dev-session.ts), [__main__.py:33](../backend/phone/__main__.py) | Differs in effect | [OpenAI 0.3 s before speech](https://developers.openai.com/api/reference/resources/realtime/client-events), [LiveKit 0.5 s](https://docs.livekit.io/agents/logic/turns/vad/) | "We keep a half-second buffer, about 0.2 s of it before you start speaking." |
| Talk-over needs 1 s of speech | [pipeline.py:42](../backend/lucent/pipeline.py) | Consistent (not identical) | [Backchannel: under 1 s and fewer than two words](https://arxiv.org/html/2503.04721v3) | "A one-second line matches how one benchmark separates 'haan' from a real interruption." |
| ...within 3 s | [pipeline.py:41](../backend/lucent/pipeline.py) | No source | none | "Our choice. Two-channel call data would set it." |
| Echo guard: 0.3 s | [TalkPage.tsx:21](../frontend/src/components/Talk/TalkPage.tsx), [LiveCall.tsx:77](../frontend/src/components/Chats/LiveCall.tsx), [__main__.py:32](../backend/phone/__main__.py) | No source | none | "An engineering margin for echo. Recordings on this hardware would set it." |
| Turn ends after 0.5 s quiet | [pipeline.py:40](../backend/lucent/pipeline.py) | Consistent | [OpenAI 500 ms](https://developers.openai.com/api/reference/resources/realtime/client-events), [LiveKit 0.5 s](https://docs.livekit.io/reference/agents/turn-handling-options/) | "Same as common voice-agent defaults." |
| Reply after a silent 1 s reading (about 0.9–1.8 s, by code arithmetic, not timed) | [pipeline.py:39](../backend/lucent/pipeline.py) | Differs (longer) | [Lex 600 ms](https://docs.aws.amazon.com/lexv2/latest/dg/session-attribs-speech.html), [Pipecat 0.6 s](https://docs.pipecat.ai/api-reference/server/utilities/turn-management/user-turn-strategies) | "Slower than usual agents. It follows from one reading a second; we have not tuned it." |
| No reply for 8 s | [flags.py:12](../backend/lucent/flags.py) | Consistent | Published timeouts run [4 s](https://docs.aws.amazon.com/lexv2/latest/dg/session-attribs-speech.html) to [10 s](https://docs.retellai.com/api-references/create-agent); [Dialogflow sets 8 s for one speech model](https://docs.cloud.google.com/dialogflow/cx/docs/concept/advanced-speech) | "Inside the 4 to 10 s that voice platforms use." |
| Two "are you there" prompts, then end | [app.py:25](../backend/api/app.py) | Consistent | [Google conversation design](https://developers.google.com/assistant/conversation-design/errors) | "Two reprompts then exit, as Google's design guidance advises." |
| Gentler after 2 talk-overs in 60 s | [matrix.py:21](../backend/lucent/matrix.py) | No source | Loose support for direction only: [overlap and conflict in political debates](https://grezesf.github.io/papers/2013-03_LetMeFinish.pdf) | "Our own number. It can only make Ava gentler." |
| **Audio and streaming** | | | | |
| One reading every 1 s | [pipeline.py:27](../backend/lucent/pipeline.py) | Brief | [Brief](Perfios_Problem_Statement.pdf) | "The brief requires at least one update a second." |
| Processing under 500 ms | [latency.ts:2](../frontend/src/lib/latency.ts) | Brief | [Brief](Perfios_Problem_Statement.pdf) | "That is the brief's target, not an industry standard." |
| Model sees last 3 s | [pipeline.py:28](../backend/lucent/pipeline.py) | Consistent | [Call-centre emotion study chose 3 s](https://arxiv.org/pdf/2110.14957v1) | "A 3 s window is consistent with published call-centre work." |
| Start-of-call quiet level: -45 dBFS for 3 s | [pipeline.py:32, 160](../backend/lucent/pipeline.py) | No source | none | "A starting value until we have 3 s of this line's noise." |
| Noise floor: 10th percentile of last 60 s, +6 dB | [pipeline.py:33, 103, 162](../backend/lucent/pipeline.py) | No source for the numbers | none | "Tracking the noise floor is a known method; the numbers are ours." |
| Floor never below -55 dBFS | [pipeline.py:34](../backend/lucent/pipeline.py) | Own data (a fault seen on the dev page); no published source | code comment | "Added after silence-level noise read as speech in our tests." |
| 0.1 s loudness frames | [pipeline.py:49](../backend/lucent/pipeline.py) | Differs (coarser) | [WebRTC 10–30 ms](https://webrtc.googlesource.com/src/+/HEAD/common_audio/vad/vad_core.c), [Silero 32 ms](https://raw.githubusercontent.com/snakers4/silero-vad/master/src/silero_vad/utils_vad.py) | "Coarser than standard detectors, chosen for simplicity." |
| Under 0.2 s voiced = silent | [pipeline.py:39](../backend/lucent/pipeline.py) | Consistent | [auditok 0.2 s](https://raw.githubusercontent.com/amsehili/auditok/master/README.rst), [Silero 0.25 s](https://raw.githubusercontent.com/snakers4/silero-vad/master/src/silero_vad/utils_vad.py) | "In line with common minimum-speech defaults." |
| Clipped: 0.99 full scale on over 1% of samples | [flags.py:8–9](../backend/lucent/flags.py) | No source | none | "A heuristic. We would test emotion error against clipped share." |
| Dropout: 3 or more zero runs of 20 ms in 1 s | [flags.py:10–11](../backend/lucent/flags.py) | No source | [A tool that uses a 10 ms minimum gap](https://essentia.upf.edu/reference/std_GapsDetector.html) | "A heuristic; 20 ms is one packet. Untested on real lines." |
| Audio sent in 0.5 s pieces | [__main__.py:31](../backend/phone/__main__.py), [use-dev-session.ts:10](../frontend/src/lib/dev/use-dev-session.ts) | Differs | Vendors recommend smaller, e.g. [AWS](https://docs.aws.amazon.com/transcribe/latest/dg/streaming.html) (figures unverified) | "Larger than speech-to-text advice; we only read once a second." |
| 175 words a minute (Mac fallback voice only) | [__main__.py:34](../backend/phone/__main__.py) | Consistent | [English conversation topics 152–170, telephone about 193–196](https://www.ldc.upenn.edu/sites/default/files/interspeech2006-towards-integrated-understanding.pdf) | "A slightly slower than average phone rate. Our main voice does not use it." |
| Speech recognition needs 0.3 s of audio | [asr.py:14](../backend/lucent/asr.py) | Not searched | none | "An implementation floor." |
| Speech service timeouts 4 s and 8 s | [groq.py:12](../backend/lucent/groq.py), [sarvam.py:24](../backend/lucent/sarvam.py) | Not searched | none | "Our fallback limits." |
| Phone gap over 1 s is not filled | [sip.py:18](../backend/phone/sip.py) | Not searched | none | "An implementation limit." |
| **Lock and pressure rules** | | | | |
| Hand off on 3 of last 5 distressed or unsure | [latch.py:59–60](../backend/lucent/latch.py) | No source; changed after voice trials | [Smoothing then thresholding is standard in keyword spotting](https://arxiv.org/pdf/2111.10592) | "Smoothing is standard; 3 of 5 is our choice by ear, and its error rate is unmeasured." |
| Under 50% confidence = unsure | [latch.py:57](../backend/lucent/latch.py) | Own data (kept after a validation sweep on an older model) | [Sweep record](HOW_IT_WORKS.md) | "Kept after a sweep on an earlier model; not re-tuned on this one." |
| Pressure needs 70% calm, 5 s in a row | [latch.py:58, 61](../backend/lucent/latch.py) | No source | none | "Deliberately strict, not calibrated." |
| 10 s of poor audio hands off | [latch.py:62](../backend/lucent/latch.py) | No source | none | "To be tested against real line faults." |
| First 2 spoken seconds cannot lock | [sessions.py:19](../backend/api/sessions.py) | Own observation; no published source | [Project docs](ARCHITECTURE.md) | "Opening seconds are often misread; 2 is our choice." |
| Distressed weight m = 0.7 | [model.py:26](../backend/lucent/model.py) | Own data gave 0.4; raised by voice trial | [MODEL.md](MODEL.md) | "Validation gave 0.4; we raised it after voice trials and have not re-measured." |
| Sigh or breathing helps if distressed is 35% or more, within 3 s | [pipeline.py:37–38](../backend/lucent/pipeline.py) | Not searched; project calls it untuned | none | "An untuned helper." |
| Sound display cut-offs | [tagger.py:38](../backend/lucent/tagger.py) | Own data (at most 1% of 300 calm validation clips fire) | code comment | "Set from calm validation clips; display and sigh helper only." |
| Crying for 2 s in a row (crying is switched off) | [pipeline.py:29–31](../backend/lucent/pipeline.py) | No source | none | "Crying is still being tested and does not lock today." |
| **Action ladder and flags** | | | | |
| Tense 3 s, then slow down | [policy.py:24](../backend/lucent/policy.py) | No source | none | "Our starting value: quick to go gentle." |
| 20 s to offer restructuring, 20 s more to hand off | [policy.py:25](../backend/lucent/policy.py) | No source | Direction only: [FCA forbearance](https://handbook.fca.org.uk/handbook/conc7/conc7s3) | "Regulators support the direction; the seconds are ours." |
| 10 calm s to step down; 60 calm s before pressure | [policy.py:26–27](../backend/lucent/policy.py) | No source | none | "Slow to go back, on purpose. Not tuned." |
| Priority customer: 8 tense s (switched off) | [profiles.py:13–14](../backend/lucent/profiles.py) | No source | none | "Not active." |
| Sudden calm: 3 angry s, then 3 calm s | [flags.py:13–14](../backend/lucent/flags.py) | No source | none | "Our pattern, untested." |
| ...each 8 dB quieter | [flags.py:15](../backend/lucent/flags.py) | Differs (stricter) | [Irritated phone speech about 4.3 dB above neutral](https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf) | "A strict cut; it will miss mild cases." |
| **Personal baseline** | | | | |
| 6 s baseline in three 2 s parts | [brief_states.py:17–18](../backend/lucent/brief_states.py) | No source for the length | [Per-speaker normalisation helps](https://cs.stanford.edu/~ssandeep/reports/SIGDIAL-10.pdf) | "Comparing with your own voice is supported; 6 s is short and was chosen because replies are short." |
| Arousal ±0.15, valence 0.05 or lower | [brief_states.py:19–21](../backend/lucent/brief_states.py) | No source (our model's own scale) | none | "Units of our model; to be set from calm validation calls." |
| Resigned: 4 dB quieter | [brief_states.py:22](../backend/lucent/brief_states.py) | Consistent | [Real phone speech: 4.1 dB](https://www.cs.columbia.edu/~julia/papers/laukkaetal11.pdf) | "Consistent with a small Swedish phone study, about 4 dB." |
| Averages over 3 s and 5 s; shown strength span 0.2 | [brief_states.py:23–24](../backend/lucent/brief_states.py) | No source | none | "Our smoothing and display choices." |
| **Voice speed** | | | | |
| 0.8 resigned, 0.85 gentle, 1.0 normal | [matrix.py:37–53](../backend/lucent/matrix.py) | No source for the multipliers | [Review linking calm voice with slow speech](https://pmc.ncbi.nlm.nih.gov/articles/PMC11931160/) (unverified) | "Small design steps, not research values." |
| 1.1 persistent | [matrix.py:38](../backend/lucent/matrix.py) | Differs | [Faster collectors went with longer delinquency (observational)](https://ideas.repec.org/a/wly/mgtdec/v43y2022i4p1091-1104.html) | "A design choice we would revisit." |
| Senior (age 60+) at 0.85, floor 0.75 | [profiles.py:8, 11–12](../backend/lucent/profiles.py) | Not searched | none | "A courtesy rule of ours." |
| **Scores and business rules** | | | | |
| Credibility: start 50, +20, -10, -10, -20 | [credibility.py:9, 11–12](../backend/lucent/credibility.py) | No source | none | "A checklist, not a probability of payment." |
| State counts after 3 s; calm share 80% | [credibility.py:10–11](../backend/lucent/credibility.py) | No source | none | "Part of the same checklist." |
| Latest pay date 10 days; 5 after 2 broken promises | [llm.py:14](../backend/lucent/llm.py), [closing.py:39](../backend/lucent/closing.py), [profiles.py:9–10](../backend/lucent/profiles.py) | Not searched; a lender's policy | none | "Demo policy; a lender sets this." |
| Offer a person after 4 stuck replies (3 in the Sarvam path); flag after 3 dodges | [flow.py:18](../backend/lucent/flow.py), [ava.py:18](../backend/api/ava.py), [agent.py:84](../backend/lucent/agent.py) | Consistent with 3, as an analogue | [A vendor example escalates after 3 fallbacks](https://developers.liveperson.com/conversation-builder-dialogs-auto-escalation-dialogs.html) | "Similar to chatbot escalation on repeated failures." |

The search also turned up figures that were never checked against the page, among them ITU-T speech levels, clipping-detector defaults and vendor latency budgets. Do not quote them to a judge.

## Data that could set the unsourced values

None of these is debt-collection speech. Nothing here has been downloaded or measured; add one to [DATASETS.md](DATASETS.md) with its role before using it.

| Data | Could set | Access and licence |
|---|---|---|
| [CANDOR](https://talkbank.org/ca/access/CANDOR.html), about 850 hours, two channels | Barge-in duration, 1 s in 3 s, talk-over count, turn pause | Apply to BetterUp, register with TalkBank and email the maintainer; the page states no licence |
| [Full-Duplex-Bench](https://github.com/DanielLin94144/Full-Duplex-Bench) clips | Interruption against backchannel rules | CANDOR subsets are gated under the CANDOR licence with no redistribution; the ICC subset has its own terms |
| [Switchboard](https://catalog.ldc.upenn.edu/LDC97S62), [Fisher](https://catalog.ldc.upenn.edu/LDC2004S13) | Overlap and pause timing on telephone speech | Catalogue pages did not load; terms and fees unverified (the project's data doc lists Switchboard as paid) |
| [SSPNet Conflict Corpus](https://grezesf.github.io/papers/2013-03_LetMeFinish.pdf) | Whether interruptions signal conflict | Terms not verified |
| The project's validation calls | 3 of 5, confidence cuts, m, baseline length, arousal and valence steps | Already held; built from mostly acted clips, so results will not transfer directly |
| Nonspeech7k and VocalSound | Crying and sigh cut-offs and run lengths | Recorded in [DATASETS.md](DATASETS.md): Nonspeech7k is not for commercial use and must never be played; VocalSound is CC BY-SA. Not re-checked |
| Recordings on the demo hardware (to collect) | Echo guard, barge-in level, noise floor | Own consented recordings |
| Real borrower calls with labels and outcomes (to obtain from a lender) | Action ladder, credibility points, poor-audio limit, sudden calm | Not available |

The method is the same for most decision rules: sweep the value on validation calls, then pick the fastest detection that stays within a fixed false-handoff budget, reported per calm call or per hour of calm talk. Check the confidence scores are calibrated before trusting 50% or 70% as probabilities. Fit credibility points against promises kept, and ask experienced collectors to mark where they would slow down or transfer to set the ladder.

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
