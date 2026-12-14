# Lucent's thresholds mostly rest on judgement

Only two values can be called "taken from" a source: the 1 s update and the 500 ms processing limit, which the [official brief](../docs/Perfios_Problem_Statement.pdf) requires. Several audio and turn-taking values are **consistent with published defaults**, including the 0.2 s minimum speech, the 0.5 s turn pause, the 3 s window and the 8 s no-reply timeout. Most decision rules (3 of 5, the 50% and 70% confidence cuts, the 3/20/60 s ladder, the credibility points, the noise-floor recipe) have **no source found**, and should be presented as untuned starting values. A few differ from practice, mainly the 0.8 to 1 s wait before replying, the 8 dB "sudden calm" drop and the 1.1 "persistent" speed. No standard sets most of these numbers, so "industry standard" here means vendor defaults, which gate on speech models rather than raw loudness as Lucent does. Today, 15 December, is the first day of the finals, so fix the wording and the documents now and leave the values alone until they can be measured.

## Say "consistent with", except for the brief's two numbers

The verdicts below separate origin from agreement. **Brief** means the number is a stated requirement. **Consistent** means a published source or default matches it, without showing that Lucent copied it. **Differs** means sources point elsewhere. **No source** means the search found nothing, which does not prove that nothing exists. **Own data** means the project's records show how it was chosen. **Not searched** means this research did not look for a source, so make no claim either way. Sources describe the code on branch `barge-in`, read and not run.

The table covers values that change what the caller hears or what Lucent decides. It leaves out screen layout, memory limits, polling intervals and language-model prompt settings.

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
| One reading every 1 s | [pipeline.py:27](../backend/lucent/pipeline.py) | Brief | [Brief](../docs/Perfios_Problem_Statement.pdf) | "The brief requires at least one update a second." |
| Processing under 500 ms | [latency.ts:2](../frontend/src/lib/latency.ts) | Brief | [Brief](../docs/Perfios_Problem_Statement.pdf) | "That is the brief's target, not an industry standard." |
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
| Under 50% confidence = unsure | [latch.py:57](../backend/lucent/latch.py) | Own data (kept after a validation sweep on an older model) | [Sweep record](../docs/HOW_IT_WORKS.md) | "Kept after a sweep on an earlier model; not re-tuned on this one." |
| Pressure needs 70% calm, 5 s in a row | [latch.py:58, 61](../backend/lucent/latch.py) | No source | none | "Deliberately strict, not calibrated." |
| 10 s of poor audio hands off | [latch.py:62](../backend/lucent/latch.py) | No source | none | "To be tested against real line faults." |
| First 2 spoken seconds cannot lock | [sessions.py:19](../backend/api/sessions.py) | Own observation; no published source | [Project docs](../docs/ARCHITECTURE.md) | "Opening seconds are often misread; 2 is our choice." |
| Distressed weight m = 0.7 | [model.py:26](../backend/lucent/model.py) | Own data gave 0.4; raised by voice trial | [MODEL.md](../docs/MODEL.md) | "Validation gave 0.4; we raised it after voice trials and have not re-measured." |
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

## The weakest answers are the ones about tuning

The project did sweep **192 latch settings on validation calls**, but on an earlier model, and then [kept 2 of 3](../docs/HOW_IT_WORKS.md). The shipped 3 of 5, 5 calm seconds and m = 0.7 came later from voice trials, and the decisions log records that **their error rates are unknown**. The same sweep showed why guessing is risky: a setting picked on one half of the speakers and scored on the other caught only 89% of distress, against 96% when picked and scored on all of them. An honest answer to "how did you set the thresholds?" is: "We swept settings on validation calls for an earlier model. We later changed them after trying them by voice, so our test numbers belong to the old settings and we say so."

Regulators support the direction of these rules and none of the numbers. The FCA requires [forbearance and no pressure](https://handbook.fca.org.uk/handbook/conc7/conc7s3) in the UK. The RBI [bans harsh recovery methods and requires a policy for financial distress](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665) for commercial banks, in force from 1 January 2027; NBFC directions were not checked. Say "regulators require no pressure; our thresholds decide from the voice when that applies."

The documents contradict the code in several places, and a judge who reads them will find the gaps.

| Document says | Code or record says | Fix |
|---|---|---|
| Stressed and resigned use a first 15–20 s baseline, about 10 s of evidence, pitch and speech rate ([HOW_IT_WORKS.md](../docs/HOW_IT_WORKS.md) lines 63, 74, 81–82; [JUDGE_QA.md](../docs/JUDGE_QA.md) lines 18, 20, 22, 97) | 6 s baseline, 3 s and 5 s averages, arousal, valence and loudness only ([brief_states.py](../backend/lucent/brief_states.py)) | Rewrite to match the code; this is the most serious |
| Thresholds picked "on validation calls only" ([JUDGE_QA.md](../docs/JUDGE_QA.md) line 79) | Changed after voice trials, as line 70 of the same file admits | Use the answer above |
| "Set on validation data" ([latch.py](../backend/lucent/latch.py) comment) | 3 of 5 was among the swept options but the sweep did not choose it | Say "tried by voice" |
| Model runs with m = 0.4 ([MODEL.md](../docs/MODEL.md)) | m = 0.7 ([model.py](../backend/lucent/model.py)) | Add the change and that it is unmeasured |
| Older latch bullets say 2 of 3 and 3 calm ([HOW_IT_WORKS.md](../docs/HOW_IT_WORKS.md) section 6) | 3 of 5 and 5 calm; the section's top table says it replaces them | Mark or trim the old bullets |
| A planted test bug is "need 3 bad windows instead of 2" ([JUDGE_QA.md](../docs/JUDGE_QA.md) line 75) | 3 is now the shipped value | Say it describes the earlier rule |
| "The half second before is kept" ([ARCHITECTURE.md](../docs/ARCHITECTURE.md) line 161) | About 0.2 s before speech is kept | "A half-second buffer is kept" |

## Change wording now and values after the finals

Changing a number on the first day of the finals would add an untested setting to a system whose current error rates are already unmeasured. These are the changes worth making once each can be rehearsed or measured. The suggested values are judgement informed by the sources, not sourced settings.

| Value | Suggestion | Why, and the risk |
|---|---|---|
| Pre-roll 0.5 s | 0.6 s to match OpenAI's lead-in, or 0.8 s for LiveKit's | Less clipping of first words; sends a little more of Ava's echo to the backend |
| Persistent speed 1.1 | 1.0, with firmness in the wording | Evidence does not favour faster collectors; lowest-risk change |
| Sudden calm 8 dB | Try about 4–5 dB | Matches the measured irritated-to-neutral gap; fires more often, and phone gain control also shifts level. It only blocks pressure |
| Reply wait about 0.9–1.8 s | Trigger from the quiet run, aiming at 0.6–0.8 s, only if calls feel slow | Faster turns; more cutting into pauses. A 500 ms threshold [catches many pauses within one speaker's turn](https://staff.fnwi.uva.nl/r.fernandezrovira/teaching/cosp/cosp2016/docs/HeldnerEdlund2010.pdf), so keeping the longer wait is defensible |
| Barge-in RMS 900 | Keep; raise toward 1000 or more if noise cuts Ava off | A [noisy-line starting point of 2200](https://raw.githubusercontent.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk/main/docs/Configuration-Reference.md) exists; `--barge-rms` changes the phone only |
| Repeated reprompt line | Rephrase the second one | [Google's guidance](https://developers.google.com/assistant/conversation-design/errors) advises rephrasing |

The energy-based speech detector deserves one honest sentence too. It is small and easy to explain, but it cannot tell speech from a TV or another talker, and no comparison with Silero or WebRTC has been run here, so do not claim equal accuracy.

## Real call data would replace most guesses

No dataset found is debt-collection speech, and no single one covers these values. Whatever is used must go into [DATASETS.md](../docs/DATASETS.md) with its role, and nothing should be tuned on a test split.

| Data | Could set | Access and licence |
|---|---|---|
| [CANDOR](https://talkbank.org/ca/access/CANDOR.html), about 850 hours, two channels | Barge-in duration, 1 s in 3 s, talk-over count, turn pause | Apply to BetterUp, register with TalkBank and email the maintainer; the page states no licence |
| [Full-Duplex-Bench](https://github.com/DanielLin94144/Full-Duplex-Bench) clips | Interruption against backchannel rules | CANDOR subsets are gated under the CANDOR licence with no redistribution; the ICC subset has its own terms |
| [Switchboard](https://catalog.ldc.upenn.edu/LDC97S62), [Fisher](https://catalog.ldc.upenn.edu/LDC2004S13) | Overlap and pause timing on telephone speech | Catalogue pages did not load; terms and fees unverified (the project's data doc lists Switchboard as paid) |
| [SSPNet Conflict Corpus](https://grezesf.github.io/papers/2013-03_LetMeFinish.pdf) | Whether interruptions signal conflict | Terms not verified |
| The project's validation calls | 3 of 5, confidence cuts, m, baseline length, arousal and valence steps | Already held; built from mostly acted clips, so results will not transfer directly |
| Nonspeech7k and VocalSound | Crying and sigh cut-offs and run lengths | Recorded in [DATASETS.md](../docs/DATASETS.md): Nonspeech7k is not for commercial use and must never be played; VocalSound is CC BY-SA. Not re-checked |
| Recordings on the demo hardware (to collect) | Echo guard, barge-in level, noise floor | Own consented recordings |
| Real borrower calls with labels and outcomes (to obtain from a lender) | Action ladder, credibility points, poor-audio limit, sudden calm | Not available |

The method is the same for most decision rules: sweep the value on validation calls, then pick the fastest detection that stays within a fixed false-handoff budget, reported per calm call or per hour of calm talk. Check the confidence scores are calibrated before trusting 50% or 70% as probabilities. Fit credibility points against promises kept, and ask experienced collectors to mark where they would slow down or transfer to set the ladder.

## Conclusion

The defensible position is not that Lucent's numbers are standard. It is that the errors they risk are mostly one-way: several of the unsourced rules can only make Ava gentler or block pressure. That argument does not cover the lock itself, where 3 of 5 and m = 0.7 decide how much distress is missed and are the two values most in need of measurement.

A good general answer for a judge is: "The update rate and latency come from the brief. Our turn-taking and audio values are consistent with published defaults where we could find them. The decision thresholds are our own starting values, and here is how we would set them with real calls."
