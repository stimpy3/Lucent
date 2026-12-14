# Lucent: technical report

Team ReBased · Perfios × Techfest IIT Bombay, Problem 1 · 14 December 2026

**Read with every number here:** the locked test ran on 12 December with the settings of that day. The demo's safety settings changed afterwards and have not been re-tested (section 4).

## 1. Framing

A collections call should stop pressing as soon as a borrower sounds distressed. Lucent judges this from **how** the borrower sounds and enforces it in code: the model only produces readings, and one small piece of plain code, the safety latch, decides what the agent may do.

**Assumptions.** One borrower per audio stream. Telephone-quality audio. A trained person can take a handoff. A missed distress costs more than a needless handoff.

**States.** Calm (includes cooperative), angry and distressed come from the model. Stressed (includes evasive) and resigned are rules on energy and mood against the borrower's own opening seconds, because none of our data labels them. Their thresholds are untuned.

## 2. Data

Public datasets, with licences and uses in [DATASETS.md](DATASETS.md).

| Use | Sets |
|---|---|
| Train, tune, test (people held out) | CREMA-D, RAVDESS (English); Hindi SER (Kaggle); MaSERC (Marathi); SUBESCO (Bengali) |
| Training and validation | OMG-Emotion (English, human arousal and valence); its test part was not scored |
| Training and validation only | BhavVani (Hindi): removed from the test after a trial quarter showed wrong labels |
| Training only | Basis (Hindi phone audio) |
| Never trained on | Rasa Tamil, EmoTa (Tamil); Kannada, German, French sets (extra check) |
| Noise | MUSAN |

**Mapping to states:** neutral, calm and happy → calm; angry → angry; sad and fear → distressed; disgust, surprise and sarcasm are left out. These are stand-ins: no public data labels borrower distress.

**Split** by speaker, 70/15/15, fixed seed. The test people were divided into four fixed quarters before any was run. Quarter 1 was a trial and is not counted; quarters 2 to 4 ran once each.

**Making clips sound like calls:** noise, a 300 to 3400 Hz band, and G.711 or AMR-NB coding.

**Whole calls** are practice calls built by joining one person's clips: a calm opening, then calm, angry, distressed or angry-then-distressed. They are not real collection calls.

**Self-recorded data.** None was used for training or for any number here, so no inter-annotator agreement applies. The demo's matched pair is recorded by the team with written consent.

## 3. Approach

**Model.** Once a second, the last 3 s of audio are cut to telephone quality and passed to a pretrained speech-emotion encoder (emotion2vec+ large, unchanged), then to our small GRU, which remembers the call and returns probabilities for calm, angry and distressed, plus arousal and valence. The distressed probability is scaled by a factor `m`.

**Decision.** A ladder proposes a step: carry on, slow down and empathise, offer restructuring, hand off. The latch decides what is allowed. A stored borrower profile can only make the agent gentler; it never opens pressure earlier or locks later.

**Safety latch** (`backend/lucent/latch.py`), as it runs today:

| Rule | Effect |
|---|---|
| 3 distressed or unsure readings of the last 5 | Locked to a person for good |
| One distressed reading (confidence 0.5 or more) | No pressure for the rest of the call, and no latest date offered |
| Pressure | Needs 5 calm readings in a row at 0.7 or more; never for a vulnerable borrower |
| Angry, stressed or resigned | Slow down; restructuring after 20 s; a person after 40 s without calming |
| Poor audio | No pressure while it lasts; 10 s of it locks |
| Any error | Locked |

The first 2 spoken seconds cannot lock the call or open pressure, but a distressed reading in them still ends pressure. A crying rule exists and is switched off while it is tested. A test walks every state the latch can reach against every kind of reading and finds no path to pressure after distress has been heard.

**Words.** A speech recogniser and a language model let the agent answer and fill in a ticket. The words never reach the emotion model, the scores, the tone or the pressure rules, and a test checks this. With the Hindi and English agent (Sarvam), words can add caution: asking to stop, or refusing the latest date, sends the call to a person.

## 4. Results

### Which settings these are

| Setting | Tested (12 Dec) | Demo today |
|---|---|---|
| `m` | 0.4 | 0.7 |
| Lock | 2 of the last 3 readings | 3 of 5 |
| Pressure opens after | 3 calm readings | 5, and never after a distressed one |
| Opening | acted on | first 2 spoken seconds cannot lock or open pressure |

The newer settings were chosen by trying them by voice. We did not run them on the test set: it had been used, and choosing settings and then re-running would be tuning on the test. **We therefore do not know the error rates of the demo's settings.**

### Every metric in the brief

| Metric | Value | Test set | Baseline |
|---|---|---|---|
| CCC arousal / valence | 0.80 / 0.49 | test clips, quarters 2–4, against another model's scores, not human ratings | not attempted |
| UAR, calm / angry / distressed | 0.50 (0.44, 0.54, 0.56 by quarter) | 3,198 test clips, unheard Tamil included | guessing 0.33 |
| Content invariance | 0.51 | 2,622 matched-text test clips | best possible text-only: 0.36 |
| Distress recall at a stated false-alarm rate | 37 to 51% by quarter at 5% (clips) | test clips | not attempted on test |
| Whole calls, trained languages | 96.5% of distress caught (83 of 86) at 21.1% wrong handoffs (48 of 228) | 19 people | emotion2vec+ as downloaded: 98.8% at 14.9% (validation only, not comparable) |
| Whole calls, Tamil (unheard) | 55.3% caught (47 of 85) at 44.9% wrong handoffs | 18 people | not attempted |
| Promise-kept prediction beyond transcript (stretch) | not attempted | | |
| Latency per update | 126–133 ms on a GPU; 702 ms on one laptop CPU; 170 ms median, 254 ms 95th percentile on an M2 CPU (demo settings, generated tone, no sound tagger) | | target 500 ms |

**Ranges** (95%, resampling whole people): trained languages, wrong handoffs 7.5 to 37.7%, caught 88.5 to 100%. Tamil, wrong handoffs 31.9 to 58.3%, caught 32.6 to 79.1%. With so few people the ranges are wide.

**Against our own targets** (wrong handoffs 15% or less, distress caught 90% or more): catching is met on trained languages; wrong handoffs are not, and Tamil misses both.

**Other baseline, validation only:** eGeMAPS features with logistic regression score 0.55 UAR on phone audio, against 0.81 for our model on the same clips. On the test, by set, UAR runs from 0.40 (Hindi) to 0.77 on trained languages and 0.32 to 0.37 on Tamil. That is below the validation figure even without Tamil, so validation overstated how well single clips carry to new people.

### Content invariance by language

| Set | Voice (ours) | Best possible text-only |
|---|---|---|
| CREMA-D, English | 0.53 | 0.35 |
| RAVDESS, English | 0.67 | 0.34 |
| SUBESCO, Bengali | 0.66 | 0.33 |
| MaSERC, Marathi (45 clips) | 0.56 | 0.33 |
| Hindi SER | 0.40 | 0.33 |
| EmoTa, Tamil (unheard) | 0.35 | 0.39 |

The text-only figure is the best any text model could do, choosing each sentence's answer on the test clips themselves. Voice beats words on every trained language and not on unheard Tamil. We have no Indian-English matched sentences.

### Noise

Telephone audio with 10 dB noise drops distress recall at 5% false alarms from 37–51% to 14–19%.

### Fairness

| Gender, whole calls | Women: wrong / caught | Men: wrong / caught |
|---|---|---|
| Trained languages (10 F, 8 M) | 24.2% / 100% | 14.6% / 100% |
| Tamil (9 F, 9 M) | 54.6% / 74.4% | 35.2% / 39.1% |

Women get more wrong handoffs; in Tamil, men's distress is missed far more often. People differ a lot, so this neither proves nor rules out bias. **Age** is known for 11 people only (20–34: 35.7% wrong; 35–49, one person: 0%; 50+: 33.3%), too few to compare. **Region** was not measured. By language: Bengali and Hindi 0% wrong, English 25.6%, Marathi 41.7% (Hindi and Marathi are one person each).

## 5. Limitations

- **Wrong handoffs are above target**, and the demo's settings are untested.
- **Calmly spoken hardship is not detected.** A borrower who says something terrible in an even voice can still be asked for a date.
- **One distressed reading ends pressure.** This is safer and will also end it for some calm speakers; calm Hindi was read as distressed far more often than calm English in validation checks (on two people). The cost has not been measured.
- Mostly acted speech, few speakers in Hindi and Marathi, no real collection calls, and no live-microphone test.
- Unheard languages are unreliable: Tamil, and in an extra check after the test, Kannada (67.5% caught).
- Sneezes, sniffs and sighs are often read as angry.
- Stressed, resigned, sudden-calm and crying thresholds are untuned.
- Promised in Round 1 and not built: separate speaker channels, a cue-group detection path, an adversarial head against word leakage, a word probe.

## 6. Ethics and responsible design

**How distress leads to a handoff in code:** audio → three probabilities → latch. No model output, script, profile or borrower's words can unlock it, and nothing reopens a locked call.

- **Failing safe.** Unclear audio counts towards a lock, long poor audio and errors lock, a lost connection hands off.
- **Vulnerability.** A borrower recorded as vulnerable is never pressured and is not asked for a pay day.
- **Notice, not consent.** The agent says the call is AI-assisted; the Sarvam agent adds that it is recorded and analysed. A real deployment needs consent under the DPDP Act, 2023 before any analysis.
- **Data kept.** Borrower audio is not saved. Live calls save per-second scores, the transcript and the ticket to a local database. With a Sarvam key, audio and words go to Sarvam, and words to Groq if its key is set.
- **A state is an estimate** about a voice, not a fact about a person, and is shown with its reason.
- **Restricted datasets** are never played.

## 7. Reproducing the numbers

The test ran at commit `e8f7b1e` (branch `langgraph-flow`); run these from `backend/` there, with the datasets and model in place ([DATASETS.md](DATASETS.md), [README](README.md)). The demo branch has different rules and will not give the same figures.

| Numbers | Command |
|---|---|
| Single clips, per quarter N = 2, 3, 4 | `python scripts/evaluate.py --engine e2v-gru --split test --part N --final` |
| Whole calls, per quarter | `python -I scripts/run_live_calls.py --engine e2v-gru --tags --cry --live-filter off --split test --part N --final` |
| Call table by language and gender | `python -I scripts/quarters_table.py` |
| Voice against text-only | `python -I scripts/test_text_only.py` |
| Extra languages | `python -I scripts/test_more_languages.py`, `test_neutral_calm.py` |

A test quarter refuses to run twice: move its saved file out of `backend/results/` to reproduce it. That commit also holds the saved result files behind these tables; the scripts still need the datasets' index files. Demo latency is read off the Dev page's timing card.
