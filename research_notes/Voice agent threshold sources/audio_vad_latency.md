# Audio level, voice activity detection, streaming and latency values

Research date: 15 Dec 2026. Verdicts: SUPPORTED / DIFFERS / NO SOURCE FOUND. "Search summary only" means the figure came from a search tool's summary of the page and the page text was not opened and checked; verify before quoting it to a judge.

## Verdict summary

| # | Value | Verdict |
|---|---|---|
| 1 | Barge-in "loud" = RMS 900 (about -31 dBFS) for 0.3 s | DIFFERS (slightly): telephony examples use RMS 1000 to 3000 for barge-in; 200 to 1200 in one local-playback mode; 0.3 s duration is inside 0.2 to 0.6 s |
| 2a | Fixed -45 dBFS for the first 3 s | NO primary SOURCE (one vendor-blog figure, not verifiable) |
| 2b | 10th percentile of last 60 s + 6 dB, floor -55 dBFS | NO SOURCE FOUND for the exact recipe; the method family (tracked noise floor + margin) is supported |
| 2c | 0.1 s frames | DIFFERS: VADs commonly use 10 to 32 ms |
| 3 | < 0.2 s voiced = silent | SUPPORTED (auditok min_dur 0.2 s, Pipecat start 0.2 s, Silero 0.25 s) |
| 4a | Clipping: >= 0.99 FS on > 1% of samples | NO SOURCE FOUND |
| 4b | Dropouts: 3+ interior exact-zero runs >= 20 ms in 1 s | NO SOURCE FOUND (20 ms is one packet length; tool defaults differ: 10 ms) |
| 5 | One reading per 1 s on last 3 s | SUPPORTED (3 s window; 1 s cadence is required by the brief) |
| 6 | < 500 ms processing per 1 s update | SUPPORTED by the official brief; it is not a published industry standard |
| 7 | 0.5 s audio pieces | DIFFERS: vendors recommend 50 to 200 ms |
| 8 | 175 words per minute at speed 1.0 | SUPPORTED as a plausible rate (within 152 to 196 wpm measured English conversation); not the macOS documented default; Mac fallback voice only |
| 9 | Energy VAD instead of neural VAD | Comparison defaults found; no source found saying energy VAD is better |

What the code does (read from the repository):
- `backend/phone/barge.py`: `Interruption(rms=900, frames=15)`, 20 ms frames of 16-bit audio, so 0.3 s in a row. `frontend/src/lib/dev/mic.ts`: `stopDetector(level = 0.027, pieces = 3)` on 0.1 s float pieces, with echo cancellation, noise suppression and auto gain all off.
- `backend/lucent/pipeline.py`: `SILENCE_DBFS=-45`, `FLOOR_MARGIN_DB=6`, `MIN_VOICE_DBFS=-55`, `MIN_SPEECH_S=0.2`, `UPDATE_S=1`, `CONTEXT_S=3`, `TURN_PAUSE_S=0.5`. The switch from the fixed level to the noise floor happens at 30 frames (3 s); the deque holds 600 frames (60 s).
- `backend/lucent/flags.py`: `CLIP_LEVEL=0.99`, `CLIP_SHARE=0.01`, `HOLE_S=0.02`, `HOLES=3`, interior runs only.
- `backend/phone/__main__.py`: `SEND_S=0.5`; `WORDS_PER_MIN=175` is used only by `mac_voice` (`say -r`), the fallback when Kokoro fails or `--mac-voice` is given. Kokoro (the default) receives only the speed multiplier. `frontend/src/lib/dev/use-dev-session.ts`: `SEND_SAMPLES = SAMPLE_RATE / 2`.
- Code comments already say the barge level and the flag rules are untuned starting values.

## 1. Is RMS 900 (about -31 dBFS), held 0.3 s, a supported barge-in level?

### Takeaway
No standard defines a barge-in level. 900 is just under the 1000 to 3000 RMS range one open-source telephony agent documents, and inside its 200 to 1200 range for local playback; the 0.3 s duration is well within common practice. Verdict: DIFFERS slightly on level, SUPPORTED on duration.

### Cited Findings
- An open-source Asterisk voice agent documents `barge_in.energy_threshold: 1000–3000. RMS energy threshold; raise on noisy lines`, `barge_in.min_ms: 250–600 ms` of sustained speech, `pipeline_min_ms: 80–250 ms`, and `pipeline_energy_threshold: 200–1200` (RMS, for local file playback, "more sensitive"). Its noisy-trunk starting point is threshold 2200, min_ms 450 (page text checked) — [AVA Configuration Reference](https://raw.githubusercontent.com/hkjarral/AVA-AI-Voice-Agent-for-Asterisk/main/docs/Configuration-Reference.md)
- Another project's pull request uses `barge_in_energy_threshold` 1000.0 and 0.4 s minimum speech, and notes that without echo cancellation a loud speaker can trigger false interruptions (search summary only) — [EON2 PR 10](https://github.com/Divyammourya/EON2/pull/10)
- A production voice agent guide uses 500 RMS with a three-frame confirmation (search summary only) — [Production Voice Agent Platform](https://ai.aalhommada.com/docs/agents/advanced/production-voice-agent)
- Asterisk ConfBridge `dsp_talking_threshold` defaults to 160, an average magnitude per sample (valid 1 to 2^15), used to decide someone is talking — [confbridge.conf.sample](https://raw.githubusercontent.com/asterisk/asterisk/master/configs/samples/confbridge.conf.sample)
- LiveKit `interruption.min_duration` defaults to 0.5 s and `min_words` to 0 — [LiveKit turn handling options](https://docs.livekit.io/reference/agents/turn-handling-options/)
- ITU-T test practice sets active speech level to -26 dBov (P.56 method), e.g. P.501 test signals and P.863 nominal level (search summary only) — [ITU-T P.501 Amd 1](https://www.itu.int/rec/dologin_pub.asp?lang=e&id=T-REC-P.501-201806-S%21Amd1%21PDF-E&type=items); [ITU-T P.863](https://www.itu.int/epublications/en/publication/itu-t-p-863-2018-03-perceptual-objective-listening-quality-prediction)

### Inferences
- 900/32768 = 0.0275, i.e. 20·log10 = -31.2 dBFS (RMS relative to a full-scale square wave, the dBov reference). The browser's 0.027 is -31.4 dBFS. The two paths match.
- -26 dBov corresponds to RMS about 1640 in 16-bit, so 900 is about 5 dB below the nominal telephony speech level. That is a defensible placement: below typical speech, above quiet noise. Real phone lines vary, so this is not evidence that it works on a given line.
- The browser path has echo cancellation off, so at -31 dBFS Ava's own voice from a loudspeaker could trigger it; `docs/ARCHITECTURE.md` already says to use headphones.

### Gaps
- No standard or paper gives a barge-in RMS level. The LiveKit and Pipecat barge-in gates are model probability or normalised loudness, not raw RMS, so they are not directly comparable.

## 2. Voice activity thresholds: -45 dBFS start, 10th percentile of 60 s + 6 dB, never below -55 dBFS, 0.1 s frames

### Takeaway
The design (track the noise floor, call speech anything a margin above it) is a standard family, but the exact numbers (10th percentile, 60 s, +6 dB, -55 floor) have no source. 0.1 s frames are coarser than the 10 to 32 ms used by standard VADs.

### Cited Findings
- auditok's default energy threshold is 50 dB (`-e`), with `min_dur` 0.2 s and `max_silence` 0.3 s — [auditok README](https://raw.githubusercontent.com/amsehili/auditok/master/README.rst). Its energy is 20·log10(RMS) on the int16 amplitude scale — [auditok signal.py](https://raw.githubusercontent.com/amsehili/auditok/master/auditok/signal.py)
- librosa `effects.split` / `trim` default `top_db = 60` below a reference (frame_length 2048) — [librosa effects.py](https://raw.githubusercontent.com/librosa/librosa/main/librosa/effects.py)
- G.729 Annex B works on 10 ms frames, marks frames with full-band energy under 15 dB (the codec's own scale, not dBFS) as noise, and builds initial noise averages over the first 32 frames (320 ms); a known weakness is failure when those first frames are very quiet (search summary only) — [Thorell thesis, Voice Activity Detection in the Tiger Platform](https://www.diva-portal.org/smash/get/diva2:21887/FULLTEXT01.pdf); code comment confirming the 15 dB test: [bcg729 vad.c](https://github.com/BelledonneCommunications/bcg729/blob/master/src/vad.c)
- ITU-T P.56 counts activity against thresholds with a 0.2 s hangover so that short structural pauses count as speech — [Kabal, Measuring Speech Activity](https://www.mmsp.ece.mcgill.ca/Documents/Reports/1999/KabalR1999.pdf). Its activity threshold sits 15.9 dB below the active speech level (search summary only) — [ITU-T P.56](https://www.itu.int/rec/T-REC-P.56/en)
- Noise-floor approaches described in patents: noise floor = mean noise energy plus a margin; minimum statistics (minimum of past frames). A textbook example thresholds at mean frame energy minus 3 dB and calls threshold choice nontrivial (search summary only) — [US 8380497](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8380497); [Aalto Speech Processing Book, VAD](https://speechprocessingbook.aalto.fi/Recognition/Voice_activity_detection.html)
- A vendor blog suggested about -45 dBFS as silence and -50 to -30 dBFS for telephony VAD. The page now redirects to the blog index, so this could not be verified. Do not cite it — [futureagi blog](https://futureagi.com/blog/voice-ai-barge-in-turn-taking-2026/)

### Inferences
- auditok's 50 dB on int16 is RMS about 316, i.e. about -40 dBFS. The project's -45 dBFS start and -55 dBFS floor are more sensitive (lower) than that default.
- -45 dBFS is about 19 dB below the -26 dBov nominal speech level, close to P.56's "15.9 dB below active level" idea. This is a rough consistency check, not support for -45.
- -55 dBFS = RMS about 58. The floor exists for a documented in-project reason (noise read as speech after digital silence, `pipeline.py` comment, 10 Dec).
- The 10th percentile is a robust version of minimum statistics.

### Gaps
- No source for the 10th percentile, the 60 s history, the +6 dB margin, or the -55 dBFS floor.
- 0.1 s frames: no source recommending them for VAD was found. They give a voiced-time resolution of 0.1 s, so "0.2 s voiced" means 2 frames.

## 3. A 1 s piece with under 0.2 s voiced is silent (and the 0.5 s turn pause)

### Takeaway
0.2 s as the minimum amount of speech is in line with common defaults (0.05 to 0.25 s). SUPPORTED. The 0.5 s pause that ends a turn is also within common defaults.

### Cited Findings
- auditok `min_dur` default 0.2 s — [auditok README](https://raw.githubusercontent.com/amsehili/auditok/master/README.rst)
- Pipecat `VAD_START_SECS = 0.2`, `VAD_STOP_SECS = 0.2` — [Pipecat vad_analyzer.py](https://raw.githubusercontent.com/pipecat-ai/pipecat/main/src/pipecat/audio/vad/vad_analyzer.py)
- Silero `min_speech_duration_ms = 250`, `min_silence_duration_ms = 100` — [Silero utils_vad.py](https://raw.githubusercontent.com/snakers4/silero-vad/master/src/silero_vad/utils_vad.py)
- LiveKit Silero plugin `min_speech_duration = 0.05` s, `min_silence_duration = 0.55` s — [LiveKit VAD](https://docs.livekit.io/agents/logic/turns/vad/)
- LiveKit endpointing `min_delay` default 0.5 s — [LiveKit turn handling options](https://docs.livekit.io/reference/agents/turn-handling-options/)
- OpenAI Realtime server VAD example: `silence_duration_ms` 500, `prefix_padding_ms` 300 (shown as an example, not stated as default) — [OpenAI VAD guide](https://developers.openai.com/api/docs/guides/realtime-vad)

### Inferences
- The minimum-speech defaults above are for continuous speech runs; the project counts total voiced time within a 1 s piece, which is a slightly looser test.
- `docs/ARCHITECTURE.md` says Ava answers only after a full silent second, so the effective end-of-turn wait is about 1 s or more, longer than the 0.2 to 0.55 s defaults.

### Gaps
- No source for "0.2 s within a 1 s block" as a rule.

## 4. Poor audio: clipping and dropout rules

### Takeaway
Both rules are reasonable heuristics with no published backing for their numbers. NO SOURCE FOUND for 0.99 / 1% / 3 holes / 20 ms.

### Cited Findings
- Clipped samples need not sit at the maximum 16-bit value, so a fixed full-scale cut can miss clipping (search summary only) — [US 9426592, Audio clipping detection](https://patentimages.storage.googleapis.com/4e/b5/53/b181505fc8647f/US9426592.pdf)
- Clipping is a nonlinear distortion that hurts speech quality and speaker recognition (speaker, not emotion; search summary only) — [Interspeech 2018, Xia et al.](https://www.isca-archive.org/interspeech_2018/xia18b_interspeech.html)
- Essentia SaturationDetector defaults: energyThreshold -1 dB, differentialThreshold 0.001 (search summary only) — [Essentia SaturationDetector](https://essentia.upf.edu/reference/std_SaturationDetector.html)
- Essentia GapsDetector defaults: `minimumTime` 10 ms, `silenceThreshold` -50 dB, and it checks the power before and after a gap to tell intentional pauses apart (page checked) — [Essentia GapsDetector](https://essentia.upf.edu/reference/std_GapsDetector.html)
- A dropout is usually defined as a brief silence bracketed by normal audio, not silence alone (search summary only) — [FTE Dropout Event](https://fte.com/WebHelpII/AES/Content/Documentation/AudioExpertSystemReferenceGuide/DropoutEvent.htm)

### Inferences
- 0.99 of full scale is -0.09 dBFS, stricter than Essentia's -1 dB energy threshold.
- The "interior runs only" rule matches the bracketed-silence definition of a dropout. 20 ms equals a common telephony packet length, so one lost zero-filled packet is the smallest hole the rule counts.
- A network or jitter buffer that fills lost packets with concealment audio instead of zeros would not be caught.
- `model.py` `phone_line` peak-normalises the audio the model hears, but `poor_audio` runs on the raw second, so clipping is judged before normalisation.

### Gaps
- No study found linking a clipped-sample share (1% or other) to speech emotion recognition error.
- No source for "3 or more holes per second".

## 5. One reading every 1 s on the last 3 s

### Takeaway
A 3 s window is well supported by published SER practice; 1 s is what the official brief requires as the minimum update rate. SUPPORTED. Published minimum useful lengths run from 0.5 to about 2.75 s.

### Cited Findings
- The official brief: "a state update at least once per second, with processing latency under 500 ms per update on a standard laptop CPU" (read from the repo PDF) — [docs/Perfios_Problem_Statement.pdf](file:///Users/soumilsinha/Documents/CodeBases/Lucent/docs/Perfios_Problem_Statement.pdf)
- A call-centre SER paper (real emergency calls and IEMOCAP): "Tests using segment sizes ranging between 1s and 4s did not lead to an improvement on either corpus, so we decided to use 3s for both systems", with 1 s overlap and zero padding; IEMOCAP average segment 4.4 s (median 3.5 s), call-centre average 1.7 s (median 1.1 s) — [Deschamps-Berger et al., arXiv 2110.14957](https://arxiv.org/pdf/2110.14957v1)
- Lin and Busso use 1 s chunks on MSP-Podcast and write that "segments as short as 0.5 secs can be used in SER tasks", so 1 s is "a good compromise"; MSP-Podcast sentences are 2.75 to 11 s — [Lin and Busso, NSF PAR 10287542](https://par.nsf.gov/servlets/purl/10287542)
- MSP-Podcast's 2.75 s lower bound was chosen so annotators can judge and features can be extracted reliably (search summary only) — [Lotfian 2018 slides](https://msp.utdallas.edu/publications/Lotfian_2018-slides.pdf)
- A 2024 study used 1.5 s clips because that is how long humans need to recognise emotion in speech (news page checked) — [Frontiers news](https://frontiersin.org/news/2024/03/20/machine-learning-predict-emotion)
- A Politecnico di Milano thesis on real-time SER uses a 3.0 s default analysis window with a configurable hop (search summary only; the PDF returned 403) — [Morcavallo thesis](https://www.politesi.polimi.it/retrieve/a0fa351a-15e8-4b32-adc5-d67f4462b15a/2026_07_Morcavallo.pdf)

### Inferences
- A 3 s window with a 1 s hop means 2 s overlap; consecutive readings are strongly correlated, so "2 of 3 readings" style rules are not three independent observations.
- In the first 2 s of a call the window is shorter than 3 s (1 s, then 2 s), below the MSP-Podcast lower bound; the code's `warmup` setting is relevant to this.

### Gaps
- No study found that tests exactly 3 s window with 1 s hop against alternatives for live calls.

## 6. Update processing under 500 ms per second of audio

### Takeaway
This is the official problem brief's requirement, so it is SUPPORTED as a target. It should not be presented as an ITU or industry standard.

### Cited Findings
- Brief: processing latency under 500 ms per update on a standard laptop CPU; latency per update against the 500 ms target is a scored metric — [docs/Perfios_Problem_Statement.pdf](file:///Users/soumilsinha/Documents/CodeBases/Lucent/docs/Perfios_Problem_Statement.pdf)
- G.114 (05/2003) advises not exceeding 400 ms one-way delay for general network planning; earlier editions noted little effect under 150 ms. This is network mouth-to-ear delay, not model processing time (search summary only) — [ITU-T G.114 summary](https://www.itu.int/dms_pubrec/itu-t/rec/g/T-REC-G.114-200305-I!!SUM-HTM-E.htm)
- Vendor voice-agent budgets: about 500 ms between responses cited as ideal (Telnyx); Twilio launch target median mouth-to-ear turn gap 1,115 ms, upper limit 1,400 ms (search summary only) — [Telnyx](https://telnyx.com/resources/low-latency-voice-ai); [Twilio](https://www.twilio.com/en-us/blog/developers/best-practices/guide-core-latency-ai-voice-agents)

### Inferences
- Since a new update arrives every 1 s, any processing time under 1 s avoids a growing backlog; 500 ms gives 2x headroom.
- The end-to-end delay before the system can react is larger than the processing figure: up to 0.5 s of chunking (value 7), up to 1 s to complete the second, plus processing.

### Gaps
- None for the requirement itself.

## 7. Audio sent in 0.5 s pieces

### Takeaway
Streaming speech services recommend much smaller pieces (50 to 200 ms). DIFFERS. It matters less here because a reading is made only once per full second.

### Cited Findings
- Google Cloud Speech-to-Text: "A 100-millisecond frame size is recommended" as a latency/efficiency trade-off (search summary only) — [Google best practices](https://docs.cloud.google.com/speech-to-text/docs/best-practices)
- AssemblyAI: frames of 20 to 1000 ms accepted, 50 to 100 ms recommended (search summary only) — [AssemblyAI network requirements](https://www.assemblyai.com/docs/streaming/network-requirements.md)
- Amazon Transcribe: 50 to 200 ms per chunk for PCM (search summary only) — [AWS Transcribe streaming](https://docs.aws.amazon.com/transcribe/latest/dg/streaming.html)

### Inferences
- 0.5 s is inside AssemblyAI's accepted range but above all three recommendations. It adds up to 0.5 s of waiting before a finished second can be processed (since 0.5 s divides 1 s evenly, the wait at a second boundary depends on alignment).
- Barge-in is not delayed by it: `barge.py` and `stopDetector` work on 20 ms / 100 ms frames before sending.

### Gaps
- No source found recommending 500 ms chunks for a voice agent.

## 8. Agent speaking rate 175 words per minute at speed 1.0

### Takeaway
175 wpm sits inside measured English conversational rates, though below the telephone average of about 193 to 196 wpm. It only drives the Mac fallback voice; the default Kokoro voice ignores it.

### Cited Findings
- Switchboard telephone conversations average 196 wpm overall, with individual conversations from 111 to 291 wpm; Fisher English telephone calls 193 wpm; topic averages 152 to nearly 170 wpm (PDF text checked) — [Yuan, Liberman and Cieri, Interspeech 2006](https://www.ldc.upenn.edu/sites/default/files/interspeech2006-towards-integrated-understanding.pdf)
- Apple's NSSpeechSynthesizer docs describe average human speech as 180 to 220 wpm; the `say -r` option is in words per minute and the man page gives no default (search summary only) — [Apple rate property](https://developer.apple.com/documentation/appkit/nsspeechsynthesizer/rate.md); [say man page](https://keith.github.io/xcode-man-pages/say.1.html)

### Inferences
- A slightly slower-than-average rate is a reasonable choice for a collections call, but no source was found prescribing a rate for such calls.
- The Kokoro speed 1.0 rate in wpm is not set by this code and was not measured; it may differ from 175, so tone "speed" may sound different between the two voices.

### Gaps
- No conversational or telephone speaking rate for Hindi found (words or syllables per minute).
- No source found for Kokoro's words per minute at speed 1.0.

## 9. Energy VAD vs neural VAD (Silero, WebRTC) and their defaults

### Takeaway
Neural VADs threshold a speech probability (usually 0.5) and WebRTC VAD uses a statistical model with four aggressiveness modes; none uses a dBFS level, so their defaults are not comparable with -45 dBFS. No source supports preferring a pure energy VAD on accuracy.

### Cited Findings
- Silero: `threshold = 0.5`, negative threshold `max(threshold - 0.15, 0.01)`, `min_speech_duration_ms = 250`, `min_silence_duration_ms = 100`, `speech_pad_ms = 30`; window 512 samples at 16 kHz or 256 at 8 kHz — [Silero utils_vad.py](https://raw.githubusercontent.com/snakers4/silero-vad/master/src/silero_vad/utils_vad.py)
- WebRTC VAD: modes 0 Quality (default, `kDefaultMode = 0`), 1 Low bitrate, 2 Aggressive, 3 Very aggressive; frames of 10, 20 or 30 ms; per-mode thresholds are internal model units — [WebRTC vad_core.c](https://webrtc.googlesource.com/src/+/HEAD/common_audio/vad/vad_core.c)
- Pipecat: `VAD_CONFIDENCE = 0.7`, start 0.2 s, stop 0.2 s, `VAD_MIN_VOLUME = 0.6` — [Pipecat vad_analyzer.py](https://raw.githubusercontent.com/pipecat-ai/pipecat/main/src/pipecat/audio/vad/vad_analyzer.py). Volume is BS.1770 loudness mapped from -110..-10 LUFS to 0..1 — [Pipecat audio utils](https://raw.githubusercontent.com/pipecat-ai/pipecat/main/src/pipecat/audio/utils.py)
- LiveKit VAD: `activation_threshold 0.5`, `min_speech_duration 0.05`, `min_silence_duration 0.55`, `prefix_padding_duration 0.5` — [LiveKit VAD](https://docs.livekit.io/agents/logic/turns/vad/)
- P.56 (level-based activity measurement) is reported accurate only above about 15 dB SNR; below that it tends to treat everything as speech (search summary only) — [Dionelis and Brookes 2016](https://spiral.imperial.ac.uk/bitstream/10044/1/41396/2/Dionelis2016.pdf)

### Inferences
- Pipecat's 0.6 minimum volume maps to about -50 LUFS (0.6 x 100 - 110). LUFS is K-weighted and not identical to dBFS RMS, but this puts Pipecat's level gate in the same region as the project's -45 to -55 dBFS, on top of a neural confidence test.
- Honest defence of the energy VAD: it is small, costs almost nothing on CPU, and is easy to explain. Its known weakness is noise, TV or other talkers, which it cannot tell from speech (`docs/JUDGE_QA.md` already lists background speech as a stated limit). The project does not document a measured comparison with Silero or WebRTC.

### Gaps
- No benchmark fetched comparing energy VAD with Silero/WebRTC on 8 kHz telephone speech; do not claim equal accuracy.
- No record in the files read of why energy VAD was chosen over a neural VAD.
