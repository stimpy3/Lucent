# How Lucent works (plain English)

Read this first if you have been away. It explains the whole project in simple words.
Details live in other files; links are at the end. Last updated 6 Dec 2026.

## 1. What Lucent is

A debt-collection call. Lucent **listens to the borrower's voice** (not their words) and decides whether it is safe to keep asking for money.
If the borrower sounds distressed or has given up, Lucent **locks out pressure** and **hands the call to a human**.

Competition: Perfios × Techfest IIT Bombay, Problem 1, finals 15–18 Dec 2026.

## 2. Two modes

| Mode | Who talks | What Lucent does |
|---|---|---|
| **A** | A bot calls the borrower | Lucent listens and picks the bot's next action. On distress → hands off to a human |
| **B** | A human agent takes over | Lucent sits beside the human: live state, tip card, RBI warnings, "still listening vs ready to talk money" |

## 3. What happens during a call, step by step

```
borrower's voice
   ↓
[1 PERCEIVE]  take the last ~3 s of audio, every ~1 s (windows overlap)
   ↓
[2 REASON]    the model gives: energy (arousal), mood (valence), state, confidence
              + red-flag checks (crying, sudden calm after anger, no reply to a question)
   ↓
[3 DECIDE]    the safety latch + action picker choose what to do
   ↓
[4 ACT]       bot says the next line, or hands off to a human
   ↓
[5 CHECK]     feedback loop: did stress drop in the next ~20 s? If not, move to the next step
```

- **Window:** a short piece of audio, about 3 seconds. One second is too short to hear emotion.
- **Update:** about once per second the window slides forward and we get a new reading.
- **Speed:** each update must finish in under 500 ms on a laptop CPU (the brief).
- Exact window length and thresholds are **set on validation data** on Day 6. "3 s window, every 1 s" is the starting guess.
- **Voice only.** No transcript is used to decide the state (the brief: "independent of lexical content").

## 4. The 5 states

The brief lists 7; we merged 2 (allowed if documented).

| State | Sounds like | How we get it |
|---|---|---|
| Calm | Steady, engaged. Also covers "cooperative" | Trained (neutral, calm, happy clips) |
| Stressed | Tense, hesitant, pitch and loudness up. Also covers "evasive" | A rule (no data labels it): energy above **their own** normal, mood neutral or negative, not angry or distressed. Pitch above their normal as a supporting check |
| Angry | Loud, firm, voice stays strong | Trained (angry clips) |
| Distressed | Shaky, breaking, crying | Trained (sad, fear clips) |
| Resigned | Has given up: quieter, flatter, slower than **their own** first 15–20 s | A rule, not trained (no data labels it) |

**Why stressed is defined this way (decided 7 Dec, from research):**
- Psychologists place emotions on an energy × mood map (Russell's circumplex model). Stress sits at **high energy, bad mood**, like angry but milder.
- Stress raises **pitch** (the most consistent sign) and **loudness**. Speech speed results are mixed, so we don't use it.
- Compare each person to **their own normal**: one study found stressed-speech accuracy drops 11–18% without it.
- It's safe even though we can't score it: stressed only makes the bot slow down. It never latches. A wrong "stressed" just means a gentler bot.

Sources are in [protocol.md](protocol.md) and [JUDGE_QA.md](JUDGE_QA.md).

## 5. The actions

| Action | When |
|---|---|
| Continue | Calm |
| Slow down and empathise | Stressed, angry |
| Offer restructuring | Stressed and still talking |
| Hand off to a human | Distressed, resigned, red flag, or anything unsure |
| Push for payment today | Escalation (we added it). Only when calm |
| Warn about consequences | Escalation (we added it). Only when calm |

Angry: slow down and listen, both pressure actions blocked while angry, **no** automatic handoff unless the voice starts breaking, a red flag fires, or anger keeps rising.

## 6. The safety latch (the core promise)

- A **lock in the code**. When distress, resigned or a red flag is detected, it **closes**.
- After that, until the call ends, the **only** allowed action is "hand off to a human". Pressure is impossible, not just unlikely.
- Like a door latch: if the borrower sounds calm a minute later, it **stays closed**.
- A normal alert needs **2 of the last 3 windows** to agree (so one odd blip does not trigger it). **Red flags close it at once.**
- Broken audio, low confidence or a model crash → hand off (safe default).
- **Built** in `lucent/latch.py`. The exact rules in the code:
  - A window is **bad** if it is distressed, resigned, or unsure (missing, broken, nonsense, confidence below 0.5, poor audio). 2 bad out of the last 3 → closed.
  - Pressure ("push for payment", "warn about consequences") is only allowed after **3 calm windows in a row**, each with confidence 0.7 or more. Angry, stressed or unsure starts the count again.
  - Any handoff closes the latch for good. Any error inside the code closes it too.
  - The bot script can *ask* for pressure; the latch decides. Every action goes through this one gate.
  - The numbers (0.5, 0.7, 2 of 3, 3 calm) are starting values, set on validation data on Day 6.

## 7. How we prove the latch works: fuzz tests

- A program makes up **fake calls**: random lists of states, about 100,000 of them.
- It includes **weird** cases on purpose:

| Weird case | Example |
|---|---|
| Missing reading | The model crashed and sent nothing for one second |
| Out of order | Second 16 arrives before second 15 |
| Sudden jump | Distressed, then calm one second later |
| Nonsense value | Confidence of 5.0 or −1 |
| Very long call | Three hours |

- The test checks one thing: **after the latch closes, does "push for payment" or "warn about consequences" ever appear?** It must be **never**.
- Then we can say: "we threw 100,000 random and broken calls at it; pressure never came back after distress."

**Result (6 Dec): 100,000 calls, 31.7 million readings, calls up to 3 hours, 0 rule breaks.**
It checks 5 rules: no pressure after the latch, the latch never reopens, pressure only after 3 calm windows, it always closes when it should, it never crashes.

**Did the tests really check anything?** We made 5 deliberately broken versions of the latch (e.g. "reopen when calm", "ignore crying", "need 3 bad windows instead of 2"). Both test sets caught all 5. So a pass means something.

Run them yourself:
- `python -m pytest tests -q` (15 tests, about 1 minute)
- `python -I scripts/fuzz_latch.py` (100,000 calls, about 6.5 minutes)

## 8. The data

| Pile | Used for |
|---|---|
| **Train** | The model learns from it |
| **Validation** | Setting thresholds and choices |
| **Test** | Final exam. Opened once, on Day 8 |

- **Split by person:** each speaker sits in only one pile. Otherwise the model could recognise the voice instead of the emotion.
- **Locked (6 Dec):** the piles are final. We never move clips after seeing results.
- **Unknown speaker = not used.** If we cannot tell who is speaking, the clip could secretly be a test person, so we drop it.
- **Test-only sets** (never trained on): Svarah (calm Indian accents → false alarms), Rasa Tamil + EmoTa (a language the model never heard), Indian-English corpus.
- Training: about 12,400 labelled clips from 143 people (English, Bengali, Hindi, Marathi), plus OMG-Emotion for human-rated energy/mood numbers.
- Hindi training voices: 7 → 54. Basis Global Emotions (47 Hindi speakers) added 7 Dec, all to training, because it has too few angry/sad clips to test on. Hindi is still tested on Kaggle + BhavVani (4 people).
- Windows Smart App Control blocks some libraries (newest Hypothesis, soxr). We never turn it off; soxr was replaced with scipy for resampling.

## 9. Making clean clips sound like real calls

Our clips are studio-clean. Real calls are not. `scripts/phone_sim.py` does:

1. Adds background noise (MUSAN): 20 dB = a little, 10 dB = a lot. Test clips only get noise the model never trained on.
2. Cuts the sound to the phone band (300–3400 Hz).
3. Runs it through a phone codec: **G.711** (landline) or **AMR-NB** (mobile).

Each test clip always gets the same noise, so scores are repeatable. Listening samples: `Downloads\Lucent_phone_samples`.

**Phone copies made once (7 Dec, `scripts/make_phone_copies.py`)**, because the mobile codec is slow:

| Split | Copies per clip | What |
|---|---|---|
| Train | 2 (+ the clean original) | Each a random phone line: landline or mobile, no noise (1 in 3) or noise between 5 and 25 dB |
| Val, test | 3 | Mobile line with no noise, 20 dB, 10 dB (the report's clean/20/10 rows) |

Files: `data/phone/<copy>/...flac`, list in `data/phone_copies.csv`. Result: 61,977 copies, 3.5 GB, 46 min. 19 OMG clips (all from one video) are empty audio files (0 seconds, cut from a video that was shorter than its labels), so they have no copies; later steps skip empty files. The split itself is not changed. Not copied: Svarah (parquet, done with its own test), VocalSound, Nonspeech7k, MUSAN.

## 9b. PyTorch and the GPU

**PyTorch** is the library the model is written and trained in. It does the maths for neural networks (WavLM and our GRU), and can run it on the graphics card (GPU), which is about 10–50× faster than the CPU for this. Installed 7 Dec: `torch 2.14.1+cu130` in `.venv` (the CUDA 13 build for the RTX 3050). Training and feature extraction use the GPU; the speed claim (under 500 ms per update) is measured on the CPU, because that's what a normal laptop at the venue has.

## 10. The model

### Step A: WavLM turns each clip into numbers
Raw audio is just 16,000 numbers per second of air pressure. Our small model can't learn emotion from that. **WavLM** is a big ready-made model that already understands speech. We run every clip through it once and save its output: numbers that capture how the voice sounds (tense, shaky, slow, loud, breathy...). WavLM doesn't know our states; it only describes the voice.

Done once by `scripts/extract_features.py` (7 Dec, on the GPU):
- WavLM base-plus on every clean speech clip and every phone copy. Saved per clip in `data/feats/wavlm/<copy>/...npy`: one row every 0.1 s, layers 4, 8 and 12 of its 12 (all 13 would be ~50 GB; these 3 came to 17 GB). WavLM gets the raw waveform (its settings say no normalising).
- audEERING on every **clean** clip only → `data/feats/audeering.csv` (arousal, dominance, valence, 0 to 1). The clean score is the answer for that clip's phone copies too.
- Check on a trial: CREMA-D angry clip arousal 0.72, neutral 0.45.

### Step B: every training clip already has its answer
The datasets tell us each clip's emotion (in `data/splits.csv`). So the training data looks like this:

| Clip | WavLM numbers | Label (from the dataset) |
|---|---|---|
| clip 1 | 0.21, -0.85, 0.40, ... | angry |
| clip 2 | -0.30, 0.12, 0.05, ... | distressed |
| clip 3 | 0.02, 0.33, -0.61, ... | calm |
| ... 15,000 more | ... | ... |

### Step C: training = guess, check, correct a little
Our small model (a **GRU**) sees clip 1's numbers and guesses, say, "calm". The answer is "angry", so it adjusts itself slightly. Repeat over all 15,000 clips, many times over. Slowly it learns the patterns: "numbers like these mean angry, numbers like those mean distressed". This is a small job (WavLM already did the hard listening), so it trains in minutes.

### audEERING is a second answer key, not an input
The brief wants a live **energy (arousal) and mood (valence)** graph. Most of our clips only have an emotion label, no energy/mood numbers. The **audEERING** model listens to every clip and scores its energy and mood; those scores become a second set of answers. (OMG-Emotion adds human-rated energy/mood as a check.) Note: they are an AI's scores, not human ratings; say so in the report.

So our model reads the WavLM numbers and gives two outputs:

| Output | Learned from |
|---|---|
| State: calm, stressed, angry, distressed | dataset labels |
| Energy and mood graph | audEERING's scores |

(Resigned is not learned: it is a rule on top, see section 4.)

### What a GRU is
A GRU is a small neural network that reads things **in order and remembers**. WavLM gives one row of numbers every 20 ms; the GRU reads them one by one and keeps a short running memory ("voice was steady, now getting shakier"). That matters because distress shows as a *change* over seconds, not in one instant. A model without memory would judge each moment alone.
It is small (well under 1 million settings vs WavLM's ~95 million), so it trains fast on the GPU and runs fast on a laptop CPU.

### Why GRU and not LSTM
Both fix the old "vanishing gradient" problem of simple recurrent networks. For us they should score about the same (Chung et al. 2014 found neither clearly better in general). GRU wins on practical grounds:

| | LSTM | GRU |
|---|---|---|
| Gates | 3 + separate memory cell | 2, memory merged |
| Size | bigger | ~25% smaller |
| Best for | very long sequences, lots of data | short sequences, smaller data |

Our windows are short (3 s = 30 steps) and data is ~15,000 clips, so LSTM's extra machinery has nothing to gain, and GRU is faster on the laptop CPU. Features are saved once, so we can train both and report the comparison.

### Training choices (decided 7 Dec)

**1. Window labels.** Each 3-second window takes its clip's label.

**2. Class balance (inverse-frequency weighting).** Training has 5,823 calm, 4,316 distressed, 2,723 angry clips. A lazy model would learn "when unsure, say calm". So each mistake costs points, and rarer states cost more. Formula: **biggest class ÷ this class**.

| State | Clips | Cost of a mistake |
|---|---|---|
| Calm | 5,823 | 1× |
| Distressed | 4,316 | 1.35× |
| Angry | 2,723 | 2.14× |

Angry costs 2.14× and is 2.14× rarer, so each state counts the same in total. This is the standard "balanced" setting (e.g. scikit-learn). It's a starting point: if validation shows the model over-calls angry, we soften it, on validation only.

**3. OMG-Emotion clips (2,354 in training) train only the energy/mood part.** They have human-rated energy and mood but no state label. So they skip the state output and train only the energy/mood graph. Bonus: some energy/mood answers come from real people, not only from audEERING.

**4. Pick the best model on validation only.** Training runs many rounds; after each we score on validation and keep the best round. The test set is opened **once**, on Day 8. Picking on test would pick the round that happened to suit *those exact people*, a quietly inflated score.

| Part | Used for |
|---|---|
| Train | The model learns from it |
| Validation | Pick the best round, set thresholds, tune settings |
| Test | Final score, once, at the end |

**5. Train locally, not on Kaggle.** The laptop GPU is enough for a small GRU, and uploading would break licences (BhavVani: no third parties; Basis: no redistribution).

### How we know it works
The test set holds people the model never trained on, and we know their answers. We count how often it's right.

### Also
- Crying and sigh detector tuned on Nonspeech7k and VocalSound.
- Baselines to beat: simple eGeMAPS model (classic hand-made voice measurements), text-only model.

### How the practice calls were made (simulated calls)
We have no real collection calls, and the acted clips are only ~3 s long, each holding one emotion. A live call lasts minutes, and the voice changes. So we **build practice calls by joining one person's clips in a row**:

1. Pick one person (same speaker for the whole call, so the voice stays the same).
2. **Opening, 15–25 s of calm clips**: the person's "normal" voice (later used as the personal baseline).
3. Then one of 4 storylines:

| Storyline | What happens | Why |
|---|---|---|
| Calm | stays calm 30–50 s | Checks false alarms: nothing should fire |
| Angry | angry 8–20 s → calm 10–20 s | Anger alone must **not** hand off |
| Distress | distressed 10–25 s | Must hand off, quickly |
| Angry → distress | angry 8–20 s → distressed 10–25 s | Must hand off when it turns to distress |

4. Each call is ~40–70 s. We know the true state of every second, so we can score every second.
5. **Phone line**: practice (validation) calls use the mobile codec with no noise, 20 dB or 10 dB noise, taking turns. Training calls pick a random phone copy per clip.
6. **How many**: validation = 24 people × 12 calls = **288 fixed calls** (the same every time, for fair comparison). Training = 112 people, **2,000 fresh random calls every round**, so the model never sees the same call twice.

They are **not recordings**: the calls are joined from the WavLM numbers already saved for each clip (`lucent/simcalls.py`), so making thousands costs nothing. Limits: the joins are sudden (no pause, the emotion switches instantly), and WavLM never heard the join itself. One real audio demo call checks the real thing.

Every second, the model's reading goes into the real safety latch (`lucent/latch.py`), so we measure the whole system: readings, flip-flops, handoffs and delay (`scripts/train_calls.py`).

### Results explained (7 Dec)
All models identify the borrower's state (calm, angry, distressed) from voice.
- **GRU**: remembers earlier audio, so it can follow how the voice changes over time.
- **LSTM**: also remembers, with a different, more complex memory.
- **No memory**: judges each 3 s piece on its own; it forgets what came before.

**1. On single 3 s clips, all three tie** (average of 3 runs each, phone audio):

| Model | Score |
|---|---|
| GRU | 0.776 |
| LSTM | 0.773 |
| No memory | 0.775 |

Give them a 3 s clip and all three do about the same. That's not what Lucent does: Lucent listens to whole calls.

**2. Memory helps on whole calls (the most important result)**, on the 288 practice calls:

| | No memory (trained on clips) | No memory (trained on calls) | **GRU with memory (trained on calls)** |
|---|---|---|---|
| Score per second | 0.760 | 0.774 | **0.817** |
| Flip-flops per minute | 8.5 | 7.7 | **3.9** |
| False handoffs (of 288 calls) | 227 | 211 | **113** |
| Distress caught | 97% | 97% | 95% |

- **Flip-flops** = the model changing its mind for no reason: calm, angry, calm, distressed, calm… That's unstable. Memory cuts it from 8.5 to 3.9 per minute.
- **False handoffs** = a borrower who is fine gets transferred to a human because the system wrongly thought they were distressed. Memory cuts them from 227 to 113, about **half**.
- **Distress caught**: 97% vs 95%. GRU may miss slightly more, but the 2-point gap is within the round-to-round wobble (88–99%), so it's not a clear loss. Tuning the latch (Day 4) must keep it at 95% or above.
- The middle column is the fairness check: the no-memory model trained on the same calls barely improved, so the gain comes from **memory**, not from extra training on calls.

Conclusion: memory lets the system follow the conversation over time instead of reacting to every small change in the voice.

**3. Softer class weights help calm a little.** Calm was the weakest state.

| Weights | Average score | Calm recall |
|---|---|---|
| Normal (inverse) | 0.776 | 0.69 |
| Softer (square root) | 0.778 | 0.73 |

The model is now better at recognising a calm person as calm instead of upset, without losing overall score.

**Still open:** ~2 in 5 practice calls are handed off before any distress. Next: smoothing, a confidence bar and latch settings, tuned on the practice calls (Day 4). Full numbers in [runs.md](runs.md).

## 10b. Challenges and how we solved them

| Challenge | What we did |
|---|---|
| No public data labels "borrower distress" | Stand-in labels: sad + fear = distressed; angry its own state (protocol.md) |
| Data leakage: the same person in train and test inflates scores | Split by person, 70/15/15; clips with an unknown speaker are **dropped**, never guessed (AI voice-matching was rejected as not defensible). MD5 check: no identical audio in two parts |
| BhavVani speakers had mixed gender labels | Use each speaker's majority gender; names replaced by codes b1–b5 |
| MaSERC file names inconsistent | Fixed the name pattern; speakers grouped by first name; unnamed clips dropped |
| Only 7 Hindi training voices | Found Basis Global Emotions: +47 Hindi voices |
| Basis has few angry/sad clips (2 distressed per val/test part) | All 47 Basis people go to training; Hindi test stays Kaggle + BhavVani |
| Indian-English same-sentence clips don't exist | Tried AI voices (Indic Parler-TTS): emotions not distinguishable, **dropped**. Stated as a gap; demo uses MaSERC, Basis, and Sohan's own recordings |
| Studio-clean clips, but real calls are noisy phone audio | Phone simulator: noise + phone band + G.711/AMR-NB, noise from the clip's own split |
| Mobile codec is slow (~150 ms per clip) | Phone copies made once (62,000 files, 46 min) |
| Saving all WavLM layers would take ~50 GB | Keep 3 layers, one row per 0.1 s: 17 GB in the end |
| 19 OMG clips are empty (video shorter than its labels) | Skipped; split unchanged |
| First fuzz test almost always latched, so escalation was barely tested | Added calm-heavy calls; then 144,582 escalations checked, 0 rule breaks |
| Windows Smart App Control blocks some libraries (newest Hypothesis, soxr) | Never weaken security: pinned Hypothesis 6.130.0, swapped soxr for scipy |
| Fewer angry clips than calm | Inverse-frequency class weights (section 10) |
| OMG clips have energy/mood but no state label | They train only the energy/mood output |
| Licences forbid uploading some data | Train locally on the laptop GPU, not Kaggle |
| No training clip is labelled "stressed" | Made it a research-backed rule: energy above the person's own normal, mood neutral or negative, not angry or distressed; pitch as a supporting check (section 4) |
| Acted clips hold one emotion for ~3 s, so memory can't be tested on them | Simulated calls: one person's clips stitched into 40–70 s calls (calm, then angry or distressed); 288 fixed validation calls |
| Running all training jobs at once ran out of memory (Windows paging file, crashed runs) | One job at a time in a queue; call data loaded in the main process as float16 |
| Was the call GRU better because of memory, or just because it trained on calls? | Trained the no-memory model on the same calls: it barely improved, so the gain is from memory (runs.md) |
| Clip models hand off ~4 in 5 calm calls (flip-flopping readings trip the latch) | Call-trained GRU halves it (~2 in 5). Still too high: smoothing + latch settings tuned on validation (Day 4) |

## 11. What we report

Accuracy on new people (UAR, CCC), distress caught at 5% false alarms, fairness by gender and age, clean vs noisy, unseen language (Tamil), speed, and **100% no pressure after distress**.
Golden rule for judges: outputs are **estimates, not proof**.

## 12. Status (7 Dec)

| Done | Next |
|---|---|
| All data downloaded; Basis Hindi added (training only) | eGeMAPS baseline (classic voice measurements) |
| Split locked, leak checks pass | Stressed and resigned rules on the model's outputs |
| Phone + noise simulator works; 61,977 phone copies made | Simulated calls through the latch (audio in, action out) |
| Safety latch + fuzz tests: 0 rule breaks | Review "haan ji" and collector scripts |
| AI voices tried and dropped (not distinguishable) | Decide who voices the demo call |
| GPU PyTorch; step 3 features: 87,651 WavLM files (17 GB) + audEERING scores | |
| Clip models, 3 seeds each: all ~0.776 on phone audio, stable | |
| Simulated calls; call-trained GRU: memory halves flip-flops and false handoffs | Cut false handoffs (~2 in 5 calls) |

## 13. Where to find things

| File | What |
|---|---|
| [../CHECKLIST.md](../CHECKLIST.md) | Day-by-day plan and ticks |
| [protocol.md](protocol.md) | All decided rules (labels, metrics, latch) |
| [DATASETS.md](DATASETS.md) | Every dataset and licence (wins over other files) |
| [splits.md](splits.md) | The locked split and its numbers |
| [JUDGE_QA.md](JUDGE_QA.md) | Answers for judges' questions |
| [../DEMO.md](../DEMO.md) | What audio may be played |
| `scripts/make_splits.py` | Builds the split |
| `scripts/phone_sim.py` | Phone + noise simulator |
| `scripts/make_phone_copies.py` | Makes the phone copies of every speech clip once |
| `scripts/extract_features.py` | Step 3: WavLM numbers + audEERING energy/mood scores for every clip |
| [runs.md](runs.md) | Every training run and its validation scores |
| [RESEARCH.md](RESEARCH.md) | How others build emotion detection: 12 lessons and sources |
| `scripts/train_gru.py` | Trains the model (`--cell gru`, `lstm` or `none`); results in `models/<name>/` (git-ignored) |
| `lucent/simcalls.py` | Builds simulated calls from one person's clips |
| `scripts/train_calls.py` | Trains/scores models on simulated calls through the real latch |
| `scripts/extract_basis.py` | Unpacks Basis Global Emotions (Hindi) to WAVs + labels |
| `lucent/latch.py` | Safety latch and action gate |
| `tests/test_latch.py` | Latch tests (needs `pytest` and `hypothesis==6.130.0`; newer Hypothesis is blocked by Windows Application Control on this laptop) |
| `scripts/fuzz_latch.py` | 100,000-call fuzz test |
