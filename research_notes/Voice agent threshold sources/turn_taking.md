# Voice agent turn-taking and barge-in thresholds: published backing (checked December 2026)

Verdicts: **SUPPORTED** = a primary source gives our value. **DIFFERS** = sources use something else. **NO SOURCE FOUND** = nothing backs it.

| # | Our value | Verdict |
|---|---|---|
| 1 | 0.3 s loud speech stops the agent | DIFFERS slightly: no default of 0.3 s found; vendor defaults are 0.2 to 0.5 s |
| 2 | 0.5 s pre-roll | SUPPORTED as a buffer length (LiveKit 0.5 s), but only about 0.2 s of ours is before speech onset (OpenAI: 0.3 s before) |
| 3 | 1 s of speech within 3 s counts | 1 s SUPPORTED as a backchannel cut-off; 3 s window NO SOURCE FOUND |
| 4 | 0.3 s echo guard | NO SOURCE FOUND |
| 5 | 0.5 s ends a turn; reply after a silent second | 0.5 s SUPPORTED; the 1 s reply wait DIFFERS (common: 0.5 to 0.8 s) |
| 6 | 8 s no response; two prompts then end | SUPPORTED (8 s is inside a 4 to 10 s spread; two reprompts matches Google's guidance) |
| 7 | 2 interruptions in 60 s makes the agent gentler | NO SOURCE FOUND for the count or window |

What the code does (read, not run): browser `frontend/src/lib/dev/mic.ts` (`stopDetector`: three 0.1 s pieces, RMS 0.027), `use-dev-session.ts` (`KEPT_PIECES = 5`), `TalkPage.tsx` (`ECHO_MS = 300`); phone `backend/phone/barge.py` (15 frames of 20 ms, RMS 900) and `__main__.py` (`KEEP_FRAMES = 25`, `ECHO_S = 0.3`); `backend/lucent/pipeline.py` (`TURN_PAUSE_S = 0.5`, `CUT_WINDOW_S = 3`, `CUT_SPEECH_S = 1.0`); `flags.py` (`NO_RESPONSE_S = 8`); `backend/api/app.py` (`CHECK_INS = 2`); `matrix.py` (`TALK_OVERS, TALK_OVER_S = 2, 60`).

## 1. Barge-in: 0.3 s of continuous loud speech (phone was 200 ms)

### Takeaway
DIFFERS slightly. No source found uses 0.3 s; defaults run from 0.2 s (Vapi, Pipecat) to 0.5 s (LiveKit), so 0.3 s sits inside the range.

### Cited Findings
- LiveKit `interruption.min_duration` default 0.5 s: "Minimum speech duration that counts as an interruption". `min_words` 0, `false_interruption_timeout` 2.0 s, `resume_false_interruption` True. The default mode can be an "adaptive" barge-in model, not plain VAD. [LiveKit turn handling options](https://docs.livekit.io/reference/agents/turn-handling-options/)
- Vapi `stopSpeakingPlan.voiceSeconds` default 0.2 (applies when `numWords` = 0, the default); `backoffSeconds` 1; a default list of 22 acknowledgement phrases never interrupts. [Vapi API reference](https://docs.vapi.ai/api-reference/assistants/create)
- Pipecat `VADParams`: `start_secs` 0.2, `confidence` 0.7, `min_volume` 0.6. [source](https://raw.githubusercontent.com/pipecat-ai/pipecat/main/src/pipecat/audio/vad/vad_analyzer.py), [docs](https://docs.pipecat.ai/server/utilities/audio/silero-vad-analyzer). Interruptions are on by default when the user turn starts (VAD or transcription); a min-words strategy is optional. [user turn strategies](https://docs.pipecat.ai/api-reference/server/utilities/turn-management/user-turn-strategies)
- LiveKit Silero VAD `min_speech_duration` 0.05 s, `activation_threshold` 0.5. [LiveKit VAD](https://docs.livekit.io/agents/logic/turns/vad/)
- Retell uses a unitless `interruption_sensitivity`, default 1. [Retell create agent](https://docs.retellai.com/api-references/create-agent)
- Amazon Lex V2 `allow-interrupt` default True; no duration threshold on the page. [Lex V2 timeouts](https://docs.aws.amazon.com/lexv2/latest/dg/session-attribs-speech.html)
- VoiceXML 2.0 `bargein` default "true"; `bargeintype` default platform-specific. [W3C VoiceXML 2.0](https://www.w3.org/TR/voicexml20/)
- Benchmark observation: GPT-4o stops 0.23 s after a true interruption but also 0.21 s on backchannels, which the authors call over-eager. [Full-Duplex-Bench v1.5](https://arxiv.org/html/2507.23159v2)

### Inferences
- The old 200 ms phone value equals Vapi's default and Pipecat's VAD start time.
- Ours is a raw loudness (RMS) gate, while the vendors above gate on a speech model (Silero or similar), so their durations are not like for like: our gate will also fire on non-speech noise that lasts 0.3 s.
- "Continuous" differs between the two paths: the browser tests the RMS of three 0.1 s pieces; the phone needs 15 consecutive 20 ms frames all above the level, which dips between syllables can reset. The phone is probably stricter. Not measured.

### Gaps
- No peer-reviewed study found that sets an optimal barge-in duration. Selfridge et al. (SIGDIAL 2013, [W13-4063](https://aclanthology.org/W13-4063/)) studies barge-in processing but was not opened for a figure.
- No dBFS standard found for the loudness level (RMS 900 / 0.027).

## 2. 0.5 s pre-roll

### Takeaway
0.5 s matches LiveKit's padding default, but our 0.5 s buffer **ends at the moment of detection**, so it holds the 0.3 s that triggered the cut plus only about 0.2 s before speech began.

### Cited Findings
- LiveKit Silero `prefix_padding_duration` 0.5 s: padding added to the beginning of each speech chunk. [LiveKit VAD](https://docs.livekit.io/agents/logic/turns/vad/)
- OpenAI Realtime `server_vad` `prefix_padding_ms` default 300 ms: audio included before detected speech. [OpenAI API reference](https://developers.openai.com/api/reference/resources/realtime/client-events)
- Research system (MIT, 2000): 200 ms padding at the beginning and end of detected utterances. [Ström and Seneff](https://sls.csail.mit.edu/archives/root/publications/2000/03082.pdf)

### Inferences
- From the code: browser keeps the last 5 pieces of 0.1 s including the current one, and fires on the 3rd loud piece (2 pieces = 0.2 s before onset). Phone keeps 25 frames of 20 ms including the current one and fires on the 15th loud frame (10 frames = 0.2 s). Effective padding is about 0.2 s: below OpenAI's 0.3 s and LiveKit's 0.5 s, equal to the MIT system's 0.2 s.
- The wording "the half second before is kept" (`docs/ARCHITECTURE.md`, `docs/SPEC-barge-in.md` says "last 0.5 s") can be read as 0.5 s before the speech. To match LiveKit in effect the buffer would need to be 0.8 s.

### Gaps
- No measurement found (or made here) of how much of a first word is clipped at 0.2 s of padding.

## 3. A cut counts only if 1 s or more of speech follows within 3 s

### Takeaway
The 1 s line has a direct analogue (Full-Duplex-Bench: a backchannel is under 1 s and fewer than two words). The 3 s window and the pair as a rule have no source.

### Cited Findings
- Full-Duplex-Bench classes a segment as a backchannel if "it has a short duration of less than 1 second" and has fewer than two words. [Full-Duplex-Bench](https://arxiv.org/html/2503.04721v3)
- LiveKit waits `false_interruption_timeout` 2.0 s of user silence after an interruption before declaring it false, then resumes speech by default. [LiveKit](https://docs.livekit.io/reference/agents/turn-handling-options/)
- Vapi filters backchannels by a word list (`acknowledgementPhrases`), not by duration. [Vapi](https://docs.vapi.ai/api-reference/assistants/create)
- LiveKit's adaptive mode treats "uh-huh", "okay", "right" as cues needing no response; no duration figure given. [LiveKit adaptive interruption](https://docs.livekit.io/agents/logic/turns/adaptive-interruption-handling/)
- Pipecat offers a minimum-words start strategy to stop "okay" interrupting (no default count). [Pipecat](https://docs.pipecat.ai/api-reference/server/utilities/turn-management/user-turn-strategies)
- In the authors' Switchboard analysis, between-speaker overlaps have a median of 205 ms and mean of 275 ms. [Levinson and Torreira 2015](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2015.00731/full)

### Inferences
- Our 1 s is accumulated voiced time (in whole-second records, pre-roll included), not one continuous second, and there is no word count. It is therefore close to, not the same as, the benchmark definition.
- A single "haan" would normally fall well under 1 s and not count; two or three in the window could add up to 1 s and count.
- Vendors usually resume the agent after a false interruption; we do not (the spec defers it).

### Gaps
- No Switchboard mean backchannel duration found in a primary source. No study found for a 3 s confirmation window.

## 4. Echo guard: 0.3 s after the agent stops

### Takeaway
NO SOURCE FOUND. No standard or vendor default for a post-playback mute was found.

### Cited Findings
- The nearest vendor settings guard something else: LiveKit `aec_warmup_duration` defaults to 3.0 s (None for outbound SIP) and ignores interruptions after the agent **starts** speaking. [LiveKit Python reference](https://docs.livekit.io/reference/python/livekit/agents/voice/)
- LiveKit `backchannel_boundary` default (1.0, 1.0): cooldown windows at the start and end of an agent turn. [LiveKit](https://docs.livekit.io/reference/agents/turn-handling-options/)
- One open-source hobby project holds its mic gate 400 ms after playback drains (not an authority). [GitHub PR](https://github.com/magicalne/pppi/pull/26)
- People reply fast: in three corpora about 40% of speaker changes overlap, only 41 to 45% of between-speaker intervals exceed 200 ms, and 70 to 82% are shorter than 500 ms. [Heldner and Edlund 2010](https://staff.fnwi.uva.nl/r.fernandezrovira/teaching/cosp/cosp2016/docs/HeldnerEdlund2010.pdf)

### Inferences
- A 0.3 s deaf period after the agent's line can drop the start of a quick "yes". The browser also awaits the `/asked` request before unmuting, which lengthens it.
- The defensible statement is: an engineering value for room and line echo, not tuned.

### Gaps
- No room-echo or acoustic-tail measurement was looked up or made.

## 5. End of turn: 0.5 s quiet run; reply after a full silent second

### Takeaway
0.5 s matches LiveKit and OpenAI defaults. The actual reply trigger (a whole 1 s record with no speech) is longer than most vendor defaults, and much longer than human turn gaps of about 0.2 s.

### Cited Findings
- LiveKit `endpointing.min_delay` 0.5 s, `max_delay` 3.0 s (0.3 and 2.5 s with its multimodal turn detector). [LiveKit](https://docs.livekit.io/reference/agents/turn-handling-options/)
- OpenAI `server_vad` `silence_duration_ms` default 500 ms. [OpenAI](https://developers.openai.com/api/reference/resources/realtime/client-events)
- Amazon Lex V2 `end-timeout-ms` default 600 ms. [Lex V2](https://docs.aws.amazon.com/lexv2/latest/dg/session-attribs-speech.html)
- Pipecat: `stop_secs` 0.2, default stop strategy is a turn-detection model; the speech-timeout strategy uses 0.6 s (shortest wait 0.8 s). [Pipecat strategies](https://docs.pipecat.ai/api-reference/server/utilities/turn-management/user-turn-strategies)
- **Changed default:** Pipecat `VADParams.stop_secs` went from 0.8 to 0.2. [Pipecat 1.0 migration](https://docs.pipecat.ai/pipecat/migration/migration-1.0)
- LiveKit Silero `min_silence_duration` 0.55 s. [LiveKit VAD](https://docs.livekit.io/agents/logic/turns/vad/)
- Deepgram endpointing page states a 10 ms default; its samples use 300 and 500 ms. [Deepgram](https://developers.deepgram.com/docs/endpointing)
- Vapi `startSpeakingPlan.waitSeconds` 0.4. [Vapi](https://docs.vapi.ai/api-reference/assistants/create)
- Nuance: `completetimeout` 0 s, `incompletetimeout` 1.5 s. [Nuance recognition timeouts](https://docs.nuance.com/nvp-for-speech-suite/appdev/reco-timeouts.html). Another Nuance reference page reportedly gives 0.25 and 0.75 s (seen in search results only, not opened). VoiceXML 2.0 leaves `completetimeout` platform-dependent. [W3C](https://www.w3.org/TR/voicexml20/)
- Human turns: most frequent between-speaker interval is a gap of about 200 ms. A 500 ms threshold captured 51.1% and 47.5% of gaps, but also 59.6% and 56.0% of **within-speaker pauses** (Swedish and HCRC Map Task). [Heldner and Edlund 2010](https://staff.fnwi.uva.nl/r.fernandezrovira/teaching/cosp/cosp2016/docs/HeldnerEdlund2010.pdf)
- Stivers et al. 2009 (10 languages, question responses), as tabulated by Levinson and Torreira: language means 7 to 468 ms (English 236 ms), modes 0 to 200 ms. [Frontiers 2015](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2015.00731/full)

### Inferences
- From the code: audio is cut into 1 s records and the reply is asked only after a record with under 0.2 s of voice. The silence needed is therefore about 0.9 to 1.8 s depending on where speech ends within a record (arithmetic on the code, not timed), plus chunking and model time. The 0.5 s value only closes the analysis turn.
- A longer wait is defensible for possibly distressed callers who pause, since 0.5 s thresholds cut many within-speaker pauses; that is our argument, not a sourced default.

### Gaps
- The Stivers PNAS page and repository copies could not be fetched (403, bot check, server error); figures are via Levinson and Torreira. The often-quoted 208 ms overall mean was not verified.
- AssemblyAI defaults differ by model version (search results only, not verified), so none is quoted.
- No study found on turn-gap timing in distressed or debt-collection speech.

## 6. No response after 8 s; two "are you still there" prompts then end

### Takeaway
SUPPORTED. 8 s sits within published no-input timeouts (4 to 10 s), and two reprompts followed by exit matches Google's conversation design guidance.

### Cited Findings
- Dialogflow CX no-speech timeout: "The default is 5 seconds, and the maximum value is 60 seconds"; for Speech-to-Text V2 `chirp_3` it says to set 8 seconds. [Dialogflow CX](https://docs.cloud.google.com/dialogflow/cx/docs/concept/advanced-speech)
- Nuance `timeout` default 7 s. [Nuance](https://docs.nuance.com/nvp-for-speech-suite/appdev/reco-timeouts.html)
- Lex V2 `start-timeout-ms` default 4,000 ms. [Lex V2](https://docs.aws.amazon.com/lexv2/latest/dg/session-attribs-speech.html)
- Retell `reminder_trigger_ms` 10,000, `reminder_max_count` 1, `end_call_after_silence_ms` 600,000. [Retell](https://docs.retellai.com/api-references/create-agent)
- OpenAI `idle_timeout_ms`: optional, 5,000 to 30,000 ms. [OpenAI](https://developers.openai.com/api/reference/resources/realtime/client-events)
- VoiceXML 2.0 `timeout`: platform-dependent. [W3C](https://www.w3.org/TR/voicexml20/)
- Google: two no-input reprompts, then exit at the max no-input; no more than 3 no-input or no-match errors in a row; rephrase rather than repeat on the first. [Google conversation design: errors](https://developers.google.com/assistant/conversation-design/errors)

### Inferences
- Our flow (silence, prompt, silence, prompt, silence, goodbye) matches the Google count. We repeat one fixed line, where the guidance suggests rephrasing.
- Google's page is design guidance for a consumer voice assistant, not evidence about collection calls.

### Gaps
- No empirical study found comparing 8 s with other values.

## 7. Two interruptions within 60 s make the agent gentler

### Takeaway
NO SOURCE FOUND for "2 in 60 s" or for any vendor feature that softens an agent after interruptions. Research only supports the direction loosely: more overlap goes with higher rated conflict.

### Cited Findings
- On the SSPNet Conflict Corpus (televised political debates), overlap ratio alone predicted high/low conflict at 74.2% UAR (hand-labelled, development set); predicted overlap alone reached 83.1% on test against an 80.8% baseline. The annotation ignores backchannels and smooth-turn-change overlap. [Grezes, Richards and Rosenberg 2013](https://grezesf.github.io/papers/2013-03_LetMeFinish.pdf)
- Amazon Connect rules can fire when "the agent has interrupted the customer for more than X times" (the opposite direction; X is user-set, no default). [Amazon Connect rules](https://docs.aws.amazon.com/connect/latest/adminguide/build-rules-for-contact-lens.html)
- Overlap is often cooperative: in Switchboard, backchannels appear in 73% of sampled overlaps. [Levinson and Torreira 2015](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2015.00731/full)

### Inferences
- Say it as: "interruption is a plausible sign of friction, so we only let it make the agent gentler; 2 in 60 s is our own untuned choice." Do not say it detects frustration.
- The one-way effect (can only tighten) is what makes an unsupported threshold low-risk.

### Gaps
- No study found linking a count of caller interruptions per minute to frustration, especially for calls with a voice agent or for debt collection.

## 8. Datasets that could measure these values

### Takeaway
CANDOR (and Full-Duplex-Bench's clips from it) is the best-documented route; Switchboard and Fisher licence terms could not be verified. None is debt-collection speech.

### Cited Findings
- CANDOR: about 850 hours of two-channel spontaneous conversation [as described in Full-Duplex-Bench](https://arxiv.org/html/2503.04721v3). Access: apply to BetterUp, then register with TalkBank and email the maintainer; the TalkBank page states no licence. [TalkBank CANDOR](https://talkbank.org/ca/access/CANDOR.html)
- Full-Duplex-Bench: CANDOR subsets only from a gated Hugging Face repository under the CANDOR Corpus License, no redistribution; ICC subset under its own terms; the repository LICENSE covers the authors' code and own data. [GitHub](https://github.com/DanielLin94144/Full-Duplex-Bench). v1.5 has 200 interruption, 99 backchannel, 100 side-talk and 100 background-speech clips. [v1.5 paper](https://arxiv.org/html/2507.23159v2)
- ICC: about 28 minutes of informal American English dialogue, used for backchannel timing. [Full-Duplex-Bench](https://arxiv.org/html/2503.04721v3)
- Switchboard: [LDC97S62](https://catalog.ldc.upenn.edu/LDC97S62); Fisher: [LDC2004S13](https://catalog.ldc.upenn.edu/LDC2004S13). Both catalog pages showed "temporarily unavailable" when fetched.

### Inferences
- Values 1, 3 and 7 could be checked on CANDOR-style two-channel data (overlap durations, backchannel versus real interruption rates); value 4 needs recordings from the demo hardware, which no corpus replaces.
- Under the project's rules, any such data would need its role recorded in `docs/DATASETS.md`, and thresholds must not be tuned on a test split.

### Gaps
- Licence and fee for Switchboard and Fisher, and terms for the SSPNet Conflict Corpus, not verified.
