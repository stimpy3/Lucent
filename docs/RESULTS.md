# Lucent: final results (12 Dec 2026)

## Read this first: which system these numbers describe

The demo has changed since the test. **Every test number below is for the 12 Dec settings, not for what runs today.**

| Setting | Tested (12 Dec) | Demo today | Effect of the difference |
|---|---|---|---|
| Distressed weighting m | 0.4 | 0.7 | More seconds read as distressed; not measured |
| Lock | 2 bad seconds of 3 | 3 of 5 | Slower to lock; not measured |
| Pressure opens after | 3 calm seconds | 5, and never after one distressed second | Stricter |
| First spoken seconds | acted on | first 2 cannot lock or open pressure; distress in them ends pressure | Not measured |
| Other | | sigh or breathing help (needs tagger weights), stressed and resigned learn from 6 s (was 15), a 40 s tense handoff | Not measured |

The newer settings were chosen by trying them by voice. They were **not** re-run on the test set: it has been used, and running it again after changing settings would be tuning on the test.

**Reproducing them:** commit `e8f7b1e` (branch `langgraph-flow`) holds the scripts, saved results and latch used here: `git checkout e8f7b1e`, then the `backend/scripts/` named below. The datasets are needed and are not in the repository ([DATASETS.md](DATASETS.md)). The scripts are not on `demo/soumil`, whose rules differ.

## Summary

| Metric asked | Our value | Test set | Baseline |
|---|---|---|---|
| CCC arousal / valence | 0.80 / 0.49 | locked test, quarters 2-4 (against another model's scores) | not attempted |
| UAR, calm / angry / distressed | 0.50 | locked test clips, quarters 2-4, unheard Tamil included | guessing 0.33; eGeMAPS on validation only: 0.55 against our 0.81 |
| Content invariance | 0.51 | 2,622 matched-text test clips | best possible text-only: 0.36 |
| Power over transcript on promises kept (stretch) | not attempted | | |
| Distress recall at a stated false-alarm rate | calls: 96.5% at 21.1% wrong handoffs; clips: 42% at 5% | 228 practice calls, trained languages; clips as above | emotion2vec+ as downloaded, validation only: 98.8% at 14.9% |
| Fairness gaps: gender, age, region | gender measured, age on 11 people, region not attempted | locked test calls | none |
| Latency per update | 170 ms median, 254 ms 95th (M2, CPU, 14 Dec, demo settings) | a generated tone on the Dev page, without the sound tagger | target 500 ms |

The latency row is for today's demo: it is read off the Dev page's timing card, so it can be repeated on any laptop. An earlier run on another laptop's CPU took 702 ms.

**Model:** emotion2vec+ large (not changed) + our GRU `calls_e2v_s42` + safety latch. Handoff setting m = 0.4. Phone-line filter off for whole calls, on for single-clip scores (sections 3 and 4).
**Test:** people the model never trained on (split by person), quarters 2–4 of the locked test, each run once.
**Calls** are practice calls built from recorded clips of one person. They are not real collection calls.

## 1. The success metrics in the brief

| Metric asked | Our result | Status |
|---|---|---|
| CCC, arousal / valence | **0.80 / 0.49** | Measured, against another model's scores, not human ratings |
| UAR, calm / angry / distressed | **0.50** on single clips (guessing = 0.33) | Measured |
| Content-invariance against a text-only model | **Voice 0.51, best possible text-only 0.36** on the same clips | Measured; no Indian-English set |
| Predicting promises kept, beyond transcript (stretch) | Not attempted | Not done |
| Distress recall at a stated false-alarm rate | Calls: **96.5% caught at 21.1% wrong handoffs** (trained languages). Single clips: **42% caught at 5% false alarms** | Measured |
| Fairness: gender, age band, region | Gender measured; age on very few people; region not measured | Partly: see section 5 |
| Streaming latency (target 500 ms) | **126–133 ms** median on GPU, full system, at the test. Today's demo on a laptop CPU: **170 ms** median, 254 ms 95th (table above). An earlier run on another laptop's CPU took 702 ms | Met on GPU and on the demo laptop; one older CPU run missed |

Single-clip figures are the three quarters averaged by clip count (3,198 clips).

## 2. Whole calls (official)

Our own targets: wrong handoffs 15% or less, distress caught 90% or more.

| Group | People | Calls | Wrong handoffs | Distress caught |
|---|---|---|---|---|
| Trained languages (English, Hindi, Bengali, Marathi) | 19 | 228 | **21.1%** (target missed) | **96.5%**, 83 of 86 (met) |
| Tamil, never trained on | 18 | 216 | **44.9%** (missed) | **55.3%**, 47 of 85 (missed) |
| All | 37 | 444 | 32.7% | 76.0%, 130 of 171 |

| Language | People | Wrong handoffs | Distress caught |
|---|---|---|---|
| Bengali | 3 | 0% | 100% |
| Hindi | 1 | 0% | 100% |
| English | 14 | 25.6% | 100% |
| Marathi | 1 | 41.7% | 50% |

"Distress caught" counts calls where distress can be heard and no wrong handoff happened first.

## 3. Single clips, by quarter

| | Quarter 2 | Quarter 3 | Quarter 4 |
|---|---|---|---|
| UAR, clean | 0.439 | 0.537 | 0.557 |
| UAR, phone line with 10 dB noise | 0.383 | 0.451 | 0.483 |
| Distress recall at 5% false alarms | 0.366 | 0.438 | 0.506 |
| Same, with 10 dB noise | 0.143 | 0.193 | 0.192 |
| CCC arousal / valence | 0.78 / 0.50 | 0.82 / 0.49 | 0.81 / 0.48 |

The 5% threshold is set on the same clips it is scored on. Noise hurts distress recall a lot.

## 4. Words against voice (content invariance)

On matched-text sets, everyone says the same sentences in different emotions, so a text-only model can only use which sentence was said. We computed the **best score any text-only model could reach** on each set (the answer for each sentence chosen on the test clips themselves, which favours text), and scored our voice model on the same clips. UAR, guessing = 0.33.

| Set | Language | Clips | Sentences | **Voice (ours)** | Best possible text-only |
|---|---|---|---|---|---|
| CREMA-D | English | 747 | 12 | **0.53** | 0.35 |
| RAVDESS | English | 116 | 2 | **0.67** | 0.34 |
| SUBESCO | Bengali | 750 | 10 | **0.66** | 0.33 |
| MaSERC | Marathi | 45 | 1 | **0.56** | 0.33 |
| Hindi (Kaggle) | Hindi | 250 | 10 | **0.40** | 0.33 |
| EmoTa | Tamil (never trained on) | 714 | 19 | 0.35 | **0.39** |
| **All** | | 2,622 | 54 | **0.51** | **0.36** |

Voice beats words on every set we trained the language of. On unheard Tamil it does not. The brief also asks for Indian-English matched sentences: we have none. Script: `backend/scripts/test_text_only.py`.

## 5. Fairness

**Gender, whole calls:**

| Group | Women: wrong / caught | Men: wrong / caught |
|---|---|---|
| Trained languages (10 F, 8 M) | 24.2% / 100% | 14.6% / 100% |
| Tamil (9 F, 9 M) | 54.6% / 74.4% | 35.2% / 39.1% |

Women get more wrong handoffs; in Tamil, men's distress is missed far more often. People differ a lot from each other, so these gaps are not proof of bias, and they do not rule it out.

**Age, whole calls** (only the CREMA-D speakers give an age):

| Age | People | Wrong handoffs | Distress caught |
|---|---|---|---|
| 20–34 | 7 | 35.7% | 100% |
| 35–49 | 1 | 0% | 100% |
| 50+ | 3 | 33.3% | 100% |

Too few people to compare. **Region:** not measured; the language table in section 2 is the closest we have.

## 6. More unheard languages (extra check, run after the test)

Run after seeing the test results, so kept separate from the official numbers. "Neutral only" leaves joy out of "calm", because joy can sound excited.

| Language | People | Wrong handoffs, calm = neutral + happy | Wrong handoffs, neutral only | Distress caught, neutral only |
|---|---|---|---|---|
| Kannada | 6 | 22.2% | 11.1% | 67.5% |
| French (acted) | 11 | 40.9% | 15.2% | 90.7% |
| German (acted) | 10, then 7 | 16.7% | 23.8% | 100% |
| Tamil | 18 | 44.9% | 28.7% | 51.4% |

German loses 3 people with too few neutral clips. French has only 6 neutral clips per actor, which repeat.

## 7. What we tried and did not ship

Training with Tamil added, to help other Dravidian languages: unheard Kannada went from 22.2% to 45.8% wrong handoffs. We kept the model without it (one training run; details in [HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 14).

## 8. Limits

- Targets for wrong handoffs are not met.
- Much of the test is acted speech. No real collection calls.
- Quarter 1 was a trial run and is not counted. After it, one Hindi set (BhavVani) was removed from the test for wrong labels.
- The test ran before the 12 Dec evening change to the stressed, resigned and silence rules.
- A live microphone was not part of this test.

Model check value (SHA-256): `0a30054c67a7d6256d3ef8a57d869b312694cf60f6ed7ad6f36897339c722440`
