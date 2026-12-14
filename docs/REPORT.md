# Technical report (draft)

Team ReBased · Perfios × Techfest IIT Bombay, Problem 1 · Draft of 10 Dec, 6 pages at most. **Incomplete: the results are validation numbers from before the 10 Dec changes.**

## 1. Framing

A collections call should stop pressing the moment a borrower sounds distressed. Lucent decides this from the sound of the voice, not the words, and enforces it in code: the model only produces readings, and one small piece of plain code (the safety latch) decides what may be done.

Assumptions: one borrower per audio stream; telephone-quality audio; a trained person is available to take a handoff; a missed distress costs more than a false handoff.

States: calm (includes cooperative), angry, distressed come from the model; stressed (includes evasive) and resigned are rules on energy and mood against the borrower's own first seconds, because no public data labels them.

## 2. Data

Public datasets only: CREMA-D, RAVDESS, BhavVani, Hindi SER, Basis, MaSERC, SUBESCO and OMG-Emotion for training and evaluation; Tamil sets and Svarah for testing only; MUSAN noise. Licences and use of each: [DATA.md](DATA.md). Split by speaker, 70/15/15, fixed seed; the test part has not been opened. Training audio is mixed with noise, narrowed to 300–3400 Hz and coded G.711 or AMR-NB.

## 3. Approach

Every second, the last 3 s are cut to telephone quality and passed to a pretrained speech-emotion encoder (emotion2vec+), then to our small GRU, which remembers the call and gives probabilities for calm, angry and distressed plus arousal and valence. The distressed probability is scaled by a factor `m`. Checks skip poor audio and note red flags (no answer to a question, sudden calm after anger; a crying add-on raises the crying flag, and a sigh or breathing tips raised distress over). An action ladder proposes; the latch decides.

The latch closes after 2 bad readings of 3 (distressed or unsure), a crying flag or 10 s of poor audio. Stressed and resigned are indicators only; sudden calm blocks pressure without closing it; silence after a question is only recorded. Closed, only a handoff is possible, and nothing reopens it. Pressure needs 3 calm, confident readings and is never allowed for a vulnerable borrower. Any error closes it.

For spoken calls, Whisper transcribes each finished turn so the agent can answer with a fitting fixed line. The words choose the line only; they never reach the model or the latch, and a test checks this.

## 4. Results

Validation, **before** the 10 Dec input and safety changes. 288 practice calls with scoring fixed beforehand.

| Metric | Value | Set | Baseline |
|---|---|---|---|
| False handoffs / distress caught | 11.5% / 97.9% (measured on 9 Dec, before these changes, not re-tested yet) | validation calls | emotion2vec+ as downloaded: 14.9% / 98.8% |
| UAR, single clips, phone audio | 0.805 | validation | eGeMAPS + logistic regression: 0.552 |
| UAR, per second on calls | 0.886 | validation | not attempted |
| False handoffs after long anger | 23% | validation calls | without memory: 45% |
| Latency per update, laptop CPU | 702 ms (our model); about 200 ms (emotion2vec+ base alone) | live | target 500 ms |
| Latch fuzz test | 0 rule breaks in 100,000 calls | generated | |
| CCC arousal and valence | not attempted | | |
| Locked test set | not attempted | | |
| Content-invariance against a text-only model | not attempted | | |
| Distress recall at a stated false-alarm rate, current system | not attempted | | |
| Fairness by gender, age, region | not attempted | | |

`m` = 0.4 was chosen by looking at an earlier call set; a stricter rule fixed beforehand gave 25.7% false handoffs. Validation has only 24 people.

## 5. Limitations

- Distress that sounds like calm cannot be detected; many acted "sad" clips sound calm to listeners.
- Training data is mostly acted and none is from collection calls.
- Few speakers for Hindi and Marathi; results differ a lot between people.
- Stressed, resigned, sudden-calm and crying thresholds are untuned, and crying was calibrated on clean audio.
- Promised in Round 1 and not built: separate speaker channels, a cue-group detection path, an adversarial head against word leakage, a text-only baseline.

## 6. Responsible design

- Distress leads to handoff through code that no model, script or words can override.
- Failures lean towards a person: unclear audio, errors and broken input count as bad readings.
- No audio is saved unless asked for. Restricted datasets are refused by name and never played.
- A state is an estimate about a voice, not a fact about a person, and is shown with its reason.
- Not yet done: a spoken notice to the borrower, consent recording, the fairness measurements.
