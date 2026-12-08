# How Lucent works (plain English)

Read this first if you have been away. It explains the whole project in simple words, and holds every decision (labels, latch rules, training choices, metrics) and every training run.
Only 3 other docs: [DATASETS.md](DATASETS.md) (data, split, licences), [JUDGE_QA.md](JUDGE_QA.md) (judges' questions and the research behind them), [../PLAN.md](../PLAN.md) (day plan and demo). Last updated 8 Dec 2026.

Research question: can borrower distress be detected from voice alone on noisy phone audio, with pressure provably blocked in code once it is detected?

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

The brief lists 7: calm, stressed, angry, evasive, distressed, resigned, cooperative. It allows merging or dropping one if public data is too thin, if the mapping is documented. No public data labels evasive or cooperative, so (decided 6 Dec):
- **evasive → stressed** (hesitation and avoidance under pressure)
- **cooperative → calm** (steady, engaged, no sign of harm)

Which dataset emotion becomes which state: [DATASETS.md](DATASETS.md) section 3.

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

**The exact rules (thresholds and window lengths are set on validation data only):**

*Stressed* (decided 7 Dec; training has calm 5,823, distressed 4,316, angry 2,723, stressed 0):
- All of: arousal (model output) clearly **above the borrower's own baseline** (first 15–20 s); valence neutral or below; the model does not say angry or distressed.
- Supporting check: pitch above the borrower's own baseline. Whether it helps is decided on validation data.
- Research basis: stress sits in the high-arousal, negative-valence area of the circumplex model (Russell 1980); stress raises pitch (F0) and loudness (systematic review, PLOS ONE 2025; F0 meta-analysis, Stress and Health 2025); without per-speaker normalisation, stressed-speech accuracy drops 11–18% (SIGDIAL 2010). Speech rate findings are mixed, so it is not used.
- Effect: triggers "slow down and empathise" and blocks escalation while it lasts; never latches.
- Report: rule-derived with no human labels to score it against, so no accuracy claim. Stress has no single agreed definition across studies (Sci. Reports 2022), so we state ours.

*Resigned* (decided 6 Dec; kept, not merged into distressed, not a trained class):
- For about 10 s or more, all of: arousal and valence both below the borrower's baseline; lower loudness; flatter pitch (smaller pitch range); slower speaking rate; shorter replies with longer pauses before answering and no interruptions.
- Always measured against the borrower's **own** first 15–20 s, never fixed levels: some people are naturally quiet, and tired or distracted people also sound low-energy.
- **Voice only. No words.** Phrases like "jo karna hai karo" are never used as a signal. Turn timing (reply length, pause before answering) is allowed because it needs no transcript.
- Resigned counts as **vulnerability** (option A, chosen 6 Dec). The brief says "a borrower in real hardship must be routed to a human immediately" and no input may produce an escalation action "once distress or vulnerability is detected". So resigned **latches like distress**.
- Accepted cost: more false alarms (tired or naturally quiet people may be handed off). The personal baseline keeps this down; report the false-alarm rate on Svarah.
- A resigned "haan ji" is never logged as a firm promise to pay.
- Report: rule-derived, no accuracy claim; shown on the demo's "haan ji" moment.

*Angry* (decided 6 Dec): its own state, not part of distress. Angry people can still be in control and willing to talk, so anger alone does not latch (section 5).

Research and papers behind all of this: [JUDGE_QA.md](JUDGE_QA.md).

## 5. The actions

| Action | When |
|---|---|
| Continue | Calm |
| Slow down and empathise | Stressed, angry |
| Offer restructuring | Stressed and still talking |
| Hand off to a human | Distressed, resigned, red flag, or anything unsure |
| Push for payment today | Escalation (we added it). Only when calm |
| Warn about consequences | Escalation (we added it). Only when calm |

Angry: slow down and listen, both pressure actions blocked while angry, **no** automatic handoff unless the voice starts breaking, a red flag fires, or anger keeps rising after the feedback loop.

Why two escalation actions were added (decided 5 Dec): the brief's four actions have none, so there would be nothing for the latch to block. With them, we can prove that once distress is latched no input produces either one. The demo shows both greyed out after the latch.

## 6. The safety latch (the core promise)

- A **lock in the code**. When distress, resigned or a red flag is detected, it **closes**.
- After that, until the call ends, the **only** allowed action is "hand off to a human". Pressure is impossible, not just unlikely.
- Like a door latch: if the borrower sounds calm a minute later, it **stays closed**.
- Three paths raise an alert: the GRU's state; two of four cue groups across two windows (agitation, withdrawal, voice breakdown, non-verbal sounds); a red flag (crying, sudden calm after agitation, no response to a direct question).
- A normal alert needs **2 of the last 3 windows** to agree (so one odd blip does not trigger it). **Red flags close it at once** (decided 5 Dec: the brief says hardship "must be routed to a human immediately").
- Resigned closes it exactly like distress (decided 6 Dec, section 4).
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

The 5 planted bugs: reopen when calm, ignore crying, need 3 bad windows instead of 2, allow pressure after the latch, allow pressure after 1 calm window.

Run them yourself:
- `python -m pytest tests -q` (15 tests incl. Hypothesis property tests, about 1 minute)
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
- Every dataset, the full split table and licences: [DATASETS.md](DATASETS.md).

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

### Baselines: what we compare against
A score like 0.78 means little alone. Three simpler models show what each part of Lucent adds:

| Baseline | What it is | What it tests |
|---|---|---|
| **eGeMAPS + logistic regression** | 88 classic hand-made voice measurements (pitch, loudness, jitter/shimmer = voice shakiness, speaking rate, spectral shape), fed to a simple linear model. The standard pre-deep-learning approach | Is the big WavLM model worth it? |
| Text-only model | Reads the words only | Proves our states come from the voice, not the words |
| Ours without the adversarial head | (The adversarial head was cut 7 Dec, so this row may be dropped) | |

**Why eGeMAPS matters:** published benchmarks find WavLM scores higher in noise (53% vs 44% at 5 dB in MERBench), but eGeMAPS **loses less** as noise is added. So we expect: eGeMAPS lower overall, flatter noise curve. If WavLM does *not* win, something in our pipeline is wrong, so it doubles as a sanity check. Nobody has published eGeMAPS vs WavLM on phone codecs, so this comparison is new.

**Result (8 Dec):** eGeMAPS 0.55 vs WavLM + GRU 0.78 on phone audio (+0.22). Unlike MERBench, eGeMAPS lost *more* to noise here (−0.09 vs −0.07 from clean to 10 dB): phone codecs damage pitch and voice-quality measurements. Full table in section 14.

Leakage checks on top: a word probe (can WavLM's numbers predict the words?) and matched-text accuracy (same sentence, different emotions).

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

**Still open:** ~2 in 5 practice calls are handed off before any distress. Next: smoothing, a confidence bar and latch settings, tuned on the practice calls (Day 4). Full numbers in section 14.

## 10b. Challenges and how we solved them

| Challenge | What we did |
|---|---|
| No public data labels "borrower distress" | Stand-in labels: sad + fear = distressed; angry its own state (DATASETS.md section 3) |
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
| Was the call GRU better because of memory, or just because it trained on calls? | Trained the no-memory model on the same calls: it barely improved, so the gain is from memory (section 14) |
| Too many separate docs (14), each topic split over several | Merged into 4 (8 Dec): this file, DATASETS.md, JUDGE_QA.md, PLAN.md |
| Clip models hand off ~4 in 5 calm calls (flip-flopping readings trip the latch) | Call-trained GRU halves it (~2 in 5). Still too high: smoothing + latch settings tuned on validation (Day 4) |
| I guessed false handoffs came from "unsure" readings, without checking | Measured first (8 Dec): 84 of 116 came from *confident* distressed readings. Rule since then: a guess is labelled a hypothesis and measured before any fix |
| The call GRU learned the clock: in every practice call distress started ~20 s in, so it read calm people as distressed from ~15 s on | Practice calls now have a random 5–60 s opening and a distress → calm storyline (`--timing varied`); retrained; the clock pattern is gone (report page 9) |
| Was memory's win just the clock shortcut? (only the GRU can track time) | Retrained both models on varied-timing calls: memory still wins (+0.03 per-second UAR, 40% fewer flip-flops, 32% fewer false handoffs) |
| Training stopped too early (kept round 2) because the per-round score is noisy | Patience raised from 5 to 10 rounds for call training; scores reported as averages over rounds, not the best single round |
| Tuning 192 latch settings on 288 calls could pick a lucky setting | Split validation people in half: pick on 12, score on the other 12. It did overfit: picked settings caught only 89% of distress on the unseen half. So we keep the current rule (97.5% on the worse half) and fix false handoffs in the model instead. Test set untouched |
| 127 of 288 calls are falsely handed off with the current rule | Measured: 109 in the calm opening, 107 set off by distressed readings; 3 people's calm voice reads as distressed 37% of the time (others 4%) |
| Were the glued clip joins in practice calls causing wrong readings? | Checked: wrong readings are spread evenly across each clip, not at joins. Not a cause |
| Which calm voices get misread? | Hindi calm read as distressed 27–29% of seconds (Bengali 2%). Listening + numbers: flat loudness is the steadiest link (ρ ≈ −0.2); speed differences were mostly between two people |
| Judging each caller against their first seconds, on the model's output | Dividing: 262 false (worse). Subtracting: 111 (small gain). Risk: a borrower distressed from the first word becomes their own "normal". So we moved to speaker normalisation on the features, retrained (testing) |
| Class weights make the model over-say "distressed" (research: prior shift) | Undoing them: 127 → 65 false, but distress caught on the unseen half drops to 89%. Same trade-off as the latch dials. Since then models are compared by their whole trade-off (false handoffs at a fixed distress-caught level), as the brief asks |

## 11. What we report

| Metric | Target |
|---|---|
| CCC (arousal, valence) | report |
| UAR (states) | report |
| Distress recall at 5% false alarms | report |
| False handoffs per hour of calm talk | report |
| Fairness gaps (gender, age band), and spread per person | report |
| Clean vs 20 dB vs 10 dB noise | report |
| Unseen language (Tamil) | report |
| By region or language | report |
| Latency per update, laptop CPU | under 500 ms |
| Handoff on scripted red flags | 100% |
| No pressure after distress | 100% |

- **Distress recall is reported twice** (decided 6 Dec): the main result uses sad + fear only; the second uses sad + fear + angry, for comparison with the 5 Dec grouping. Never pick between them after seeing test results.
- Baselines and leakage checks: section 10.
- Golden rule for judges: outputs are **estimates, not proof**.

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
| [../PLAN.md](../PLAN.md) | Day-by-day plan and ticks, demo rules (what audio may be played), call scripts |
| [DATASETS.md](DATASETS.md) | Every dataset, the locked split, licences (wins over other files on data) |
| [JUDGE_QA.md](JUDGE_QA.md) | Answers for judges' questions, the 12 research lessons, all sources |
| [../Lucent_Abstract.md](../Lucent_Abstract.md) | Round 1 abstract as submitted (frozen, not updated) |
| `scripts/make_splits.py` | Builds the split |
| `scripts/phone_sim.py` | Phone + noise simulator |
| `scripts/make_phone_copies.py` | Makes the phone copies of every speech clip once |
| `scripts/extract_features.py` | Step 3: WavLM numbers + audEERING energy/mood scores for every clip |
| `scripts/train_gru.py` | Trains the model (`--cell gru`, `lstm` or `none`); results in `models/<name>/` (git-ignored) |
| `lucent/simcalls.py` | Builds simulated calls from one person's clips |
| `scripts/train_calls.py` | Trains/scores models on simulated calls through the real latch |
| `scripts/tune_latch.py` | Diagnoses false handoffs and tunes the latch dials on validation calls (half-split check) |
| `scripts/explain_calm_errors.py` | Which voice measurements (eGeMAPS, clip length) go with calm clips being read as distressed; within dataset and person, both halves |
| `scripts/test_personal_baseline.py` | Quick test of a per-caller baseline on saved readings, plus "starts distressed" safety calls |
| `scripts/check_calm_errors.py` | Where calm seconds get read as distressed: by time since a clip join, by dataset and acted emotion, by phone condition |
| `scripts/egemaps_baseline.py` | Simple baseline: 88 eGeMAPS measurements + logistic regression |
| `scripts/make_report.py` | Builds the training/validation report: `docs/report/Lucent_training_report.pdf` + PNG graphs |
| `scripts/extract_basis.py` | Unpacks Basis Global Emotions (Hindi) to WAVs + labels |
| `lucent/latch.py` | Safety latch and action gate |
| `tests/test_latch.py` | Latch tests (needs `pytest` and `hypothesis==6.130.0`; newer Hypothesis is blocked by Windows Application Control on this laptop) |
| `scripts/fuzz_latch.py` | 100,000-call fuzz test |
| `scripts/make_splits.py` rules | [DATASETS.md](DATASETS.md) section 4 |

## 14. Training runs log (full numbers)

Every run: settings, seed, result. **Validation only**; the test set has not been opened. Add new runs at the end.
UAR = average of the recall for each state (calm, angry, distressed). Chance = 0.33.
CCC = agreement on energy (a) and mood (v), 1 = perfect. Mostly against audEERING's AI scores, so it is agreement with that model, not with humans.

### 7 Dec: first runs (`scripts/train_gru.py`, seed 42, defaults)
Settings: 3 s windows, batch 128, AdamW lr 1e-3, class weights calm 1 / angry 2.14 / distressed 1.35, stop after 6 rounds with no gain. Train 15,197 clips, val 3,143. About 10–25 min each on the RTX 3050.

| Run | Memory | Settings | Best round | UAR clean | Phone, no noise | Phone 20 dB | Phone 10 dB | Recall at 20 dB (calm / angry / distressed) | CCC a / v at 20 dB |
|---|---|---|---|---|---|---|---|---|---|
| gru_s42 | GRU | 299k | 8 | 0.820 | 0.797 | 0.789 | 0.755 | 0.69 / 0.89 / 0.79 | 0.89 / 0.65 |
| lstm_s42 | LSTM | 365k | 12 | 0.815 | 0.789 | 0.787 | 0.762 | 0.68 / 0.88 / 0.80 | 0.90 / 0.61 |
| nomem_s42 | none | 101k | 29 | 0.830 | 0.795 | 0.782 | 0.758 | 0.74 / 0.84 / 0.77 | 0.89 / 0.64 |

What it says:
- All three are about the same (~0.78 on phone audio, against 0.33 by chance). One seed only, so differences of 0.01 are noise; repeat with 3 seeds.
- Memory (GRU/LSTM) doesn't help **on these clips**: each acted clip holds one emotion for ~3 s, so there is no change over time to remember. Memory is meant for live calls, where the voice changes; that needs the simulated calls to test.
- GRU vs LSTM: same score, GRU is ~20% smaller. Supports keeping GRU.
- Noise costs about 4 points (0.80 → 0.76 from no noise to 10 dB).
- Calm is the weakest (0.69): the class weights may push too hard toward angry. Try softer weights on validation.
- The model leans most on WavLM layer 4 (weight ~0.5).

### 7 Dec: simulated calls (`lucent/simcalls.py`, `scripts/train_calls.py`)
How the calls are built: section 10. Scored once per second, fed into the real latch (`lucent/latch.py`).

Trial (48 calls without distress, clip GRU gru_s42 reading each second's last 3 s): the latch closed wrongly on **44 of 48** calls; the readings flip about 14 times a minute, and the latch's "2 of 3 bad windows" (bad includes confidence < 0.5) fires on that noise. This is the main problem to fix: memory (call-trained GRU), smoothing, and latch thresholds set on validation.
Trial call training (1 short round, from gru_s42): distress calls caught 93%, median 3.4 s after the distressed part starts, but false latches still high.

Clip models scored on all 288 validation calls (each second judged from its last 3 s):

| Model | Second UAR | Recall calm / angry / distressed | Flips/min (beyond the true changes) | Distress calls caught | Median delay | Calls latched too early (false) |
|---|---|---|---|---|---|---|
| gru_s42 (clip) | 0.729 | 0.62 / 0.80 / 0.77 | 12.8 | 97% | 3.3 s | **233 / 288** |
| nomem_s42 (clip) | 0.760 | 0.75 / 0.80 / 0.74 | 8.5 | 97% | 3.1 s | **227 / 288** |

"Caught" counts only distress calls that were not already wrongly latched before the distressed part. The false-latch count is the headline problem: with these readings and the current latch numbers, about 4 in 5 calls are handed off before any distress. Distress itself is caught fast.

7 Dec, ~20:00: running the call GRUs and the 9 seed runs at the same time ran out of memory (Windows "paging file too small"; DataLoader shared memory failed). gru_s1 died at round 8, and both call runs died in round 1. Fix: one job at a time, call training loads data in the main process (float16), seed runs use 2 helper processes. All restarted in one chain.

### 7 Dec, night: 3 seeds, softer weights, and the memory check

Clip models, 3 seeds each (val UAR on phone audio, mean of no noise / 20 dB / 10 dB):

| Model | Seed 42 | Seed 1 | Seed 2 | **Mean** | Calm recall at 20 dB (mean) |
|---|---|---|---|---|---|
| GRU, inverse weights | 0.781 | 0.773 | 0.773 | **0.776** | 0.69 |
| GRU, sqrt (softer) weights | 0.784 | 0.775 | 0.774 | **0.778** | 0.73 |
| LSTM | 0.779 | 0.770 | 0.771 | **0.773** | 0.73 |
| No memory | 0.778 | 0.772 | 0.776 | **0.775** | 0.74 |

What it says:
- All four are tied (spread between seeds ~0.008 is bigger than the gaps between models). On single clips, memory and cell type don't matter. Expected: a 3 s clip holds one emotion.
- Results are stable across seeds (±0.004), so 0.78 is a real number, not luck.
- Softer weights: same UAR, calm recall up from 0.69 to 0.73. Small but useful (fewer calm seconds read as upset). Keep sqrt as an option for the next call run.

Memory check: is the call GRU's gain from memory, or just from training on calls?
`calls_nomem_init_s42` = the no-memory model (each second judged from its last 3 s only) trained on the same simulated calls, started from nomem_s42. Scores are **averaged over rounds 5 onward** (the best single round is noisy; the GRU's best-round 0.853 was a lucky round).

| Model on the 288 validation calls | Second UAR | Flips/min | Distress caught | Delay | False handoffs |
|---|---|---|---|---|---|
| No memory, clip-trained (before) | 0.760 | 8.5 | 97% | 3.1 s | 227 |
| **No memory, call-trained** | 0.774 | 7.7 | 97% | 2.6 s | 211 |
| **GRU (memory), call-trained**, from clip model | **0.817** | **3.9** | 95% | 2.5 s | **113** |
| GRU (memory), call-trained, from scratch | 0.813 | 4.5 | 96% | 2.2 s | 155 |

Answer: **the gain is from memory.** Training the no-memory model on calls barely helped (+0.014 UAR, flips 8.5 → 7.7, false 227 → 211). Adding memory on the same calls: +0.04 UAR, flips halved, false handoffs halved. Starting the GRU from the clip model beats starting from scratch (fewer false handoffs).

Still open: 113 of 288 calls (~2 in 5) are handed off before any distress. Day 4: smoothing + confidence bar + latch settings, tuned on these validation calls.
Note: call training picks its best round on second UAR only; false handoffs jump around between rounds (68–157). Next call run should also save the round with the best false-handoff count, or select on both.

### 8 Dec: simple baseline (eGeMAPS + logistic regression)
`scripts/egemaps_baseline.py`: 88 eGeMAPS voice measurements (openSMILE, eGeMAPSv02 functionals) per clip, logistic regression with balanced class weights. Same clips, split and phone conditions as the clip models (train: clean + 2 phone copies, 38,586 measurements; val: 3,143 clips × 4 conditions). C picked on validation (0.01 / 0.1 / 1: 0.545 / 0.552 / 0.551).

| Model | Studio clean | Phone, no noise | Phone 20 dB | Phone 10 dB | **Phone mean** |
|---|---|---|---|---|---|
| eGeMAPS + logistic regression | 0.610 | 0.570 | 0.561 | 0.524 | **0.552** |
| WavLM + GRU (3-seed mean) | 0.819 | 0.794 | 0.783 | 0.750 | **0.776** |

- WavLM + GRU beats the simple baseline by **+0.22 UAR** on phone audio. The big model is clearly worth it.
- Noise: eGeMAPS loses 0.09 from clean to 10 dB (15% of its score), WavLM + GRU 0.07 (8%). So here the classic features drop **more**, not less. This differs from MERBench (eGeMAPS dropped less with added noise, JUDGE_QA.md, research lesson 7); our noise also goes through phone codecs, which damage pitch and voice-quality measurements.

### 8 Dec: false handoffs, diagnosed and partly fixed
**Diagnosis first** (`scripts/tune_latch.py`, yesterday's call GRU, old latch): of 116 false handoffs, 84 were tripped only by confident *distressed* readings, 24 by distressed + unsure, 8 only by unsure. So the starting guess (the "unsure" rule) was wrong. They happened mostly 15–40 s into calm parts. In calm-only calls, the model's distressed probability rose from ~0% to ~17% between 10 and 20 s: it had learned **when** distress usually starts in our practice calls (fixed 15–25 s opening), not only how it sounds.

**Fix:** varied-timing practice calls (random 5–60 s opening, new distress → calm storyline), both for training and for a new set of 288 validation calls (same 24 people). Both models retrained the same way (from the clip models, patience 10). Averages over rounds 5+:

| On varied-timing validation calls | Per-second UAR | Flips/min | False handoffs (of 288) | Distress caught |
|---|---|---|---|---|
| Yesterday's call GRU (fixed timing), old latch | n/a | n/a | 137 | 97% |
| No memory, varied training | 0.785 | 7.9 | 224 | 97% |
| **GRU, varied training** | **0.818** | **4.8** | **153** | 98% |

Memory still wins after removing the shortcut, by less than before (the shortcut inflated yesterday's gap). Selected GRU = round 2 (`calls_gru_varied_s42`); the score per round is flat (0.81–0.83), so later rounds didn't help.

**Latch tuning** on that model (192 settings: smoothing 1/2/3/5 s, unsure line 35–50%, distressed bar any/60/70/80%, rule 2 of 3 / 3 of 4 / 3 of 5):

**Held-out check (the honest number).** The 24 validation people were split into two halves of 12 (balanced by dataset). A setting was picked on one half (plateau pick: its neighbours must also be good) and scored on the other half it was never picked on, both ways round. Result: **48 false handoffs, but only 89% of distress caught**. On all 24 people the same kind of pick had looked like 71 false at 96% caught, so tuning on all 24 overstated the safety. The tuning overfits on distress caught.

So instead of one "best" setting, the options, with "worst half" = distress caught on the half the setting was not chosen on:

| Setting (all: no smoothing, 2 of 3) | False handoffs (of 288) | Caught, all 24 | Caught, worse half | Median delay |
|---|---|---|---|---|
| **Current rule** (unsure < 50%, any distressed) | 127 | 98.9% | **97.5%** | 3.0 s |
| Distressed counts only if ≥ 80% sure | 91 | 97.3% | 94.2% | 3.8 s |
| Same + unsure < 40% | 60 | 95.1% | 91.2% | 3.85 s |

("Caught" counts calls with distress that were not already handed off earlier, so the number of distress calls differs a little per row.)

- **Decision for now: keep the current rule.** Only it stays above 95% caught on unseen people. Missing distress is the worse mistake. The "≥ 80% sure" option is close (94%) and is the team's call.
- Where the 127 come from (diagnosis on this model): 109 happen in the calm opening; 107 are set off by distressed readings (83 only distressed, 24 both), 20 only by unsure readings.
- Who: 22 of 24 people have at least one; the top 3 cause 32 (25%). Those 3 are read as distressed in 37% of their calm seconds, everyone else in 4%. Matches Wagner et al. 2023 (fair across sexes, not across individual speakers). For the other people a few short wrong seconds are enough to trip 2 of 3.
- **Next fix: personal baseline** (judge each borrower against their own first seconds), then re-tune the latch with the same held-out check. It is a hypothesis until measured; we don't yet know how many false handoffs it removes.
- `lucent/latch.py` unchanged.

**Two quick checks on where the wrong readings come from** (`scripts/check_calm_errors.py`, same model and calls, calm parts only; result in `docs/report/calm_errors.json`):

1. *Are wrong seconds bunched at the joins between glued clips?* **No.** Share of calm seconds read as distressed, by time since the clip started: 0–1 s 8.7%, 1–2 s 9.0%, 2–3 s 10.7%, 3 s+ 8.2%. The seconds that trip false handoffs are also spread out (32 / 48 / 38 of 118). So the way practice calls are glued together is not what causes the false handoffs.
2. *Which calm clips are read as distressed?*

| Calm clips from | People | Calm seconds read as distressed | Calls falsely handed off |
|---|---|---|---|
| SUBESCO (Bengali) | 4 | 2% | 27% |
| CREMA-D (English) | 14 | 7–8% | 44% |
| RAVDESS (English) | 4 | 10% neutral/calm, 17% happy | 52% |
| Hindi Kaggle | 2 | 27–29% | 62% |
| Phone line: quiet / some noise / loud noise | all | 8% / 9% / 11% | |

- Hindi calm speech is read as distressed about 3–4× as often as English. Only 2 Hindi validation people, so this is a strong signal on a small sample; why it happens (the acting, the recordings, or too little Hindi calm in training) is not known yet.
- Listening (8 Dec, `data/listen_calm_errors/`, code names only): misread Hindi calm clips sounded crisp and direct; correctly read ones sounded slow with stretched words. Tested with numbers (`scripts/explain_calm_errors.py`, 2,114 calm clip copies; Spearman ρ between each eGeMAPS value and the model's "distressed" reading, computed inside each dataset and each person, and kept only if it holds in both halves of the validation people; result in `docs/report/calm_error_features.json`):

| Measure | Across all datasets | Inside each person | Hindi |
|---|---|---|---|
| Speech rate (beats per second) | 0.02, halves disagree | 0.03 | k3 (misread, 49% average reading) is a bit faster than k5 (11%): 3.61 vs 3.45 |
| Length of voiced stretches ("stretched words") | −0.02, halves disagree | −0.03 | k3 0.17 s vs k5 0.22 s; inside each person ρ only −0.18 / 0.02 |
| **Loudness variation** (how much loudness goes up and down) | **−0.24**, both halves −0.20 | **−0.18** | k3 flatter (0.70 vs 0.83); inside k3 ρ −0.27 |
| Variation in spectral flux (how fast the sound changes) | −0.20, both halves | −0.11 | |

  - The speed difference that was heard is real (k3 speaks faster, with shorter voiced stretches), but it is mostly a difference between the two people. Inside one person, speed hardly changes the reading. With 2 Hindi people we can't tell whether speed matters or something else about k3.
  - The steadiest link: **calm clips with flat loudness are read as distressed**, in every dataset, inside each person and in both halves. This fits the usual description of sad speech as flatter (not checked against a source today). The link is modest (ρ ≈ −0.2), so the model uses many cues, not one simple rule.
- **Quick personal-baseline test** (`scripts/test_personal_baseline.py`, saved readings, no retraining, latch rule unchanged; `docs/report/personal_baseline_quick.json`). Baseline = the caller's average reading over their first 10 s (decided before running).

| Version | False handoffs (of 288) | Distress caught |
|---|---|---|
| No baseline (today) | 127 | 99% |
| Divide readings by the baseline | **262 (worse)** | 100% of the 25 left |
| Subtract the baseline "distressed" share (second try, after seeing the first) | 111 | 95% (93 of 98) |

  - Why dividing failed (measured): a typical calm baseline is 83% calm, 5% angry, 7% distressed. Dividing by it boosts angry and distressed about 11–16× against calm, so later readings become unsure or tip to distressed (of the 262: 93 set off by unsure only, 83 by distressed only, 86 by both).
  - Subtracting helps a little (−13%) and costs a little safety. Ceiling check: the 3 stand-out people cause 32 of 127, so a fix aimed only at unusual voices can't remove most false handoffs.
  - "Starts distressed" calls (distress from the first second, 144 calls re-run through the model): the divide version still caught all 144, but the practice calls always open calm, which flatters any baseline method.
  - Conclusion: a baseline on the model's output gives a small gain at best. A baseline on the voice features (normalise each caller's features, retrain) is untested.
- **Class weights (research: "prior shift").** Papers on imbalanced training say a model trained to treat rare classes as more important over-predicts them in use, and the fix is to undo it on the output with Bayes' rule ([Tian et al. 2020](https://arxiv.org/abs/2010.11820); [Dockès et al. 2021](https://arxiv.org/abs/2107.09947)). The call model trained with weights calm 1, angry 7.1, distressed 4.74. Undoing them on the saved readings (no retraining):

| Readings | False handoffs (of 288) | Caught (all) | Caught (worse half) |
|---|---|---|---|
| As now | 127 | 98.9% | 97.5% |
| Weights half undone | 83 | 96.4% | 91.8% |
| Weights fully undone | 65 | 95.0% | 89.1% |

  - Same trade-off as the latch dials: fewer false handoffs, more missed distress on unseen people. Undoing the weights moves *along* the trade-off line; only a better model moves the *line*. So models are compared from now on by their whole trade-off (false handoffs vs distress caught), which is also what the brief asks: "distress-detection recall … at a stated false-alarm rate".
  - Research also says neutral speech is often confused with sad, because neutral is often said in a low, flat tone ([Machine vs human on DES](https://arxiv.org/abs/1009.0108); [THAI-SER](https://arxiv.org/abs/2507.09618)). Our "distressed" includes sad, and our measured link (flat loudness → read as distressed) fits this. Speaker normalisation from each person's own speech is an established fix ([Busso et al. 2013, iterative feature normalisation](https://msp.utdallas.edu/publications/Busso_2013_2.pdf)).
  - Acted training data transfers poorly to natural speech ([Milner et al. 2022](https://arxiv.org/abs/2207.02104)); our practice calls are acted, so real-call false handoffs are unknown until tested on natural speech and our own recordings.
- **Speaker normalisation, retrained (`calls_gru_spknorm_s42`, `--norm_k 200`)**: each 0.1 s of features minus the caller's running "normal" (call so far, pulled towards the training-wide average; the caller's own 20 s weigh as much as that average). k fixed before training, not tuned. Same settings as v1 otherwise. Best round 12 (per-second UAR 0.851 vs 0.83). Scored by `scripts/compare_call_models.py` (`docs/report/compare_call_models.json`), current handoff rule:

| | v1 (`calls_gru_varied_s42`) | Speaker-normalised |
|---|---|---|
| False handoffs (of 288) | **127** | 139 |
| Distress caught, worse half | 97.5% | 97.8% |
| Best false count with worse half ≥ 95% (class-weight correction swept 0–1) | **127** | 129 |
| "Starts distressed" calls caught | **141 / 144** | 137 / 144 |
| Hindi calls falsely handed off | **62.5%** | 87.5% |
| Bengali (SUBESCO) calls falsely handed off | 27% | **17%** |
| Women / men false-handoff rate | 44% / 44% | 47% / 49% |

  - **No gain: v1 stays.** Higher per-second score, but not fewer false handoffs at the same safety, slightly worse on "starts distressed" and on Hindi. Not uploaded as v2. Training ended at round 22; best stayed round 12.
  - **Why it didn't help (measured, `scripts/why_spknorm.py`, `docs/report/why_spknorm.json`):**

| | v1 | Normalised |
|---|---|---|
| False handoffs at 0–10 s / 10–20 s | 42 / 33 | **28 / 27** (better) |
| False handoffs at 20–40 s / after 40 s | **23 / 29** | 35 / 49 (worse) |
| Calm seconds read distressed, 0–10 s | 7.2% | **5.1%** |
| Calm seconds read distressed, after 40 s | **8.2%** | 9.6% |
| Share of feature differences due to who is speaking (calm openings) | 3.6% | 1.0% |
| People better / same / worse | | 7 / 5 / 12 |

    1. It did its job on the features: differences between people dropped by about three quarters (3.6% → 1.0%).
    2. But who is speaking was only a small part of the feature differences to begin with (3.6%), which limits how much this fix could ever help.
    3. It helped early in calls and hurt late in calls, the opposite of what was expected (the caller's own normal only dominates after ~20 s). Why late calls got worse is **not yet known**; one hypothesis: in training calls, the running normal also soaks up the angry/distressed parts, so the model learned to read "change from a mixed normal" and over-reacts to small changes in long calm stretches. Testable by updating the normal only from seconds read as calm, or freezing it after the first ~20 s.
    4. Mixed per person: 7 better, 12 worse; one Hindi person 4 → 10, one Bengali person 8 → 4.
  - Lesson: per-second UAR (what training picks the best round by) does not track false handoffs. Selecting rounds by false handoffs at fixed safety would match the goal better (to try).
- Even 2–8% wrong seconds gives 27–44% false handoffs: a call has dozens of calm seconds and 2 bad out of 3 is enough. For the current rule to work, wrong "distressed" seconds on calm people must get close to zero. Noise makes this only a little worse.

Graphs for all of this: `docs/report/Lucent_training_report.pdf` (`scripts/make_report.py`).

