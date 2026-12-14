# How Lucent works (plain English)

Read this first if you have been away. It explains the whole project in simple words, and holds every decision (labels, latch rules, training choices, metrics) and every training run.

**Update 10 Dec (branch `dev/soumil`):** notes marked "10 Dec" say where something below has changed; section 15 lists what was built. The code now sits in `backend/` (so `lucent/latch.py` below is `backend/lucent/latch.py`), `frontend/` and `docs/`.
**Update 13 Dec (branch `demo/soumil`):** the product was cut down to a small demo; section 16 says what changed. Scripts, saved results and the call desk named below are not in this code: wherever this file says `main`, it means the full version (commit `4b29ad2`, `main` before this demo was merged).
**Update 15 Dec:** the demo is merged into `main`. Sections 4 to 7 record decisions as they were made; the rules the demo runs are in the table at the top of section 6.
Other docs include [DATASETS.md](DATASETS.md) (data, split, licences), [JUDGE_QA.md](JUDGE_QA.md) (judges' questions and the research behind them), [DEMO.md](DEMO.md) (demo rules and scripts). Last updated 8 Dec 2026.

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
| Stressed | Tense, hesitant, pitch and loudness up. Also covers "evasive" | A rule (no data labels it): energy above **their own** normal, mood neutral or negative, not angry or distressed |
| Angry | Loud, firm, voice stays strong | Trained (angry clips) |
| Distressed | Shaky, breaking, crying | Trained (sad, fear clips) |
| Resigned | Has given up: lower energy and quieter than **their own** first 6 speaking seconds | A rule, not trained (no data labels it) |

**Why stressed is defined this way (decided 7 Dec, from research):**
- Psychologists place emotions on an energy × mood map (Russell's circumplex model). Stress sits at **high energy, bad mood**, like angry but milder.
- Stress raises **pitch** (the most consistent sign) and **loudness**. Speech speed results are mixed, so we don't use it.
- Compare each person to **their own normal**: one study found stressed-speech accuracy drops 11–18% without it.
- It's safe even though we can't score it: stressed only makes the bot slow down. It never latches. A wrong "stressed" just means a gentler bot.

**The exact rules (`lucent/brief_states.py`; starting values, not tuned on validation data):**

*Stressed* (decided 7 Dec; training has calm 5,823, distressed 4,316, angry 2,723, stressed 0):
- All of, averaged over the last 3 speaking seconds: arousal (model output) at least 0.15 **above the borrower's own normal** (first 6 speaking seconds); valence 0.05 or lower; the model says calm.
- Research basis: stress sits in the high-arousal, negative-valence area of the circumplex model (Russell 1980); stress raises pitch (F0) and loudness (systematic review, PLOS ONE 2025; F0 meta-analysis, Stress and Health 2025); without per-speaker normalisation, stressed-speech accuracy drops 11–18% (SIGDIAL 2010). Speech rate findings are mixed, so it is not used.
- Effect: triggers "slow down and empathise" and blocks escalation while it lasts; never latches.
- Report: rule-derived with no human labels to score it against, so no accuracy claim. Stress has no single agreed definition across studies (Sci. Reports 2022), so we state ours.

*Resigned* (decided 6 Dec; kept, not merged into distressed, not a trained class):
- All of, averaged over the last 5 speaking seconds: arousal at least 0.15 below the borrower's normal; speech at least 4 dB quieter; the model says calm. Pitch, speaking rate, valence and reply timing are not used.
- Always measured against the borrower's **own** first 6 speaking seconds, never fixed levels: some people are naturally quiet, and tired or distracted people also sound low-energy.
- How "their own normal" is set (`lucent/brief_states.py`): the first 6 speaking seconds (15 until 13 Dec: replies are too short) are split into 3 parts of 2 s. Each part gets its average energy (arousal) and its typical loudness (median dB). The 2 parts closest to each other are averaged and the odd one out is dropped, so one odd stretch (a shout, a cough, a quiet aside) cannot shift the normal. Not tested on real calls yet.
- **Voice only. No words.** Phrases like "jo karna hai karo" are never used as a signal. Turn timing would be allowed because it needs no transcript, but the rule does not use it.
- Resigned counts as **vulnerability** (option A, chosen 6 Dec). The brief says "a borrower in real hardship must be routed to a human immediately" and no input may produce an escalation action "once distress or vulnerability is detected". So resigned **latches like distress**.
- **10 Dec:** resigned is still detected and shown and blocks pressure, but **no longer locks the call**. Whether it should lock is undecided (section 6).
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

**10 Dec:** the hand-off row above now means distressed, crying (switched off for now), anything unsure, or a long stretch of poor audio. Resigned slows the bot down instead (section 6).

**Built 9 Dec: the action ladder** (`lucent/policy.py`). It picks which action to *ask* for; `CallGuard` still has the final word, so it can only make the bot gentler, never pushier.

| Borrower | Ladder asks for |
|---|---|
| Calm | Whatever the bot script wants (the guard allows pressure only after 3 calm, confident windows) |
| Angry, stressed or resigned | Slow down and empathise |
| Still tense after 20 speaking seconds | Offer restructuring |
| Calm for 10 speaking seconds in a row | Back to normal, but pressure requests become "continue" for another 60 calm seconds |
| Distressed | Nothing new: the latch hands off |

- It never asks for a handoff by itself, so the measured false-handoff numbers do not change.
- 20 / 10 / 60 s are starting values, not tuned on data.
- Tested 9 Dec: `scripts/fuzz_latch.py` still holds (20,000 calls), plus a ladder fuzz run (20,000 random calls, 4.0 M steps): it never asked for a handoff itself and never passed on pressure within 70 calm seconds of tension. 0 breaks.
- Demo: `--pushy-bot` makes the simulated bot script ask "push for payment today" every second, so the dashboard shows the ladder and the latch turning it down. The dashboard shows the reason for each action.

Why two escalation actions were added (decided 5 Dec): the brief's four actions have none, so there would be nothing for the latch to block. With them, we can prove that once distress is latched no input produces either one. The demo shows both greyed out after the latch.

## 6. The safety latch (the core promise)

**As it runs now (15 Dec, `main`).** This replaces any older number below.

| Rule | Now |
|---|---|
| Lock to a person | 3 distressed or unsure readings of the last 5; crying (switched off); 10 s of poor audio; 40 s tense without calming; asking for a person; any error |
| One distressed reading (confidence 0.5 or more) | No pressure and no latest date for the rest of the call |
| Pressure opens | After 5 calm readings in a row at 0.7 or more; never for a vulnerable borrower |
| Resigned, sudden calm, no reply | Block pressure, do not lock |
| First 2 spoken seconds | Cannot lock or open pressure; a distressed reading still ends pressure (15 Dec) |
| Distressed weighting, baseline | m = 0.7; stressed and resigned learn the normal from 6 spoken seconds |

**What Lucent promises to catch (decided 8 Dec).** Lucent detects what can be *heard* as distress in the voice, not what a person feels inside. Voice is one channel, over phone audio, without the context, behaviour and background a human collector would also use. If a person sounds calm to human listeners, Lucent cannot reliably tell them apart from a calm person, and we say so rather than forcing a guess.

| Case | Lucent's job |
|---|---|
| Distress people can hear (crying, shaky, fearful, sad tone) | Detect and hand off (the trained model) |
| Getting quieter, flatter, giving up during the call | Detect from the change against the caller's own start (the resigned rule) and hand off |
| Distress that sounds the same as calm in the audio | A stated limit, not a target |

So the safety bar (≥ 95% caught) is measured on distress that listeners can hear. Clips acted as sad/fear that most listeners heard as calm are not counted as misses (CREMA-D voice-only votes; section 14, 8 Dec).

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

**10 Dec: what locks the call now.** This replaces the resigned and red-flag lines above where they differ.

| What is detected | Shown on screen | Pressure | Locks the call |
|---|---|---|---|
| Distressed, or unsure (missing, broken, confidence below 0.5): 2 of the last 3 | yes | blocked | **yes** |
| Crying red flag | switched off (`CRY_CUT = None`), still being tested | | would lock at once |
| Resigned | yes | blocked while it lasts | no, undecided |
| Sudden calm after anger | yes | blocked while it lasts | no, undecided |
| No reply to a question for 8 s | yes | blocked | no, undecided |
| Poor audio (clipped or dropping) | yes | blocked while it lasts | only after 10 s of it in a row |

- **Poor audio is skipped, like silence:** the model is not asked about it and it is not a bad window. Good audio resets the 10 s count; silence does not. 10 s is a starting value, to be tested.
- "Blocked while it lasts" means pressure opens again after 3 calm, confident windows. **Open point:** the brief says no input may produce an escalation once distress or vulnerability is detected. For resigned, sudden calm and silence that is only fully true if they lock.
- To make one of them lock: add it to `LOCKING_STATES` or `LOCKING_FLAGS` in `latch.py` **and**, in the full call desk (commit `4b29ad2`), in `frontend/src/lib/guard.ts`. The next point is about that version only.
- The desk's copy of the latch (`guard.ts`) is held to `latch.py` by `backend/tests/test_latch_sync.py`: both get the same hand-written and 1,500 random calls and must give the same action, lock, reason and allowed actions.
- A borrower marked vulnerable is never offered pressure, whatever they sound like.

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
(10 Dec: the checked rules now include "crying, 2 bad of 3 or 10 s of poor audio always closes it" and "never any pressure on a vulnerable borrower"; the commands run from `backend/`.)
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
A score like 0.78 means little alone. Simpler models show what each part of Lucent adds:

| Baseline | What it is | What it tests |
|---|---|---|
| **eGeMAPS + logistic regression** | 88 classic hand-made voice measurements (pitch, loudness, jitter/shimmer = voice shakiness, speaking rate, spectral shape), fed to a simple linear model. The standard pre-deep-learning approach | Is the big WavLM model worth it? |
| **emotion2vec+ features + PCA + logistic regression** (branch `e2v-pca-simple`, 10 Dec) | Same features as our e2v GRU, averaged over each 3 s window, shrunk with PCA, then a linear model. No GRU, no memory | Does the GRU earn its place over a plain classifier? |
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
| The call was strictly turn by turn: a borrower could not interrupt (15 Dec) | Speaking over an ordinary line now stops Ava. Two talk-overs in a minute make her gentler and close pressure; they never lock a call or change a voice score. Judged by timing only; values untuned, tried with a generated voice, not yet with a person |
| A code review found safety gaps around the latch: distress in the 2 warm-up seconds was forgotten; Ava read those seconds as calm; she could push after poor audio had withdrawn it; the offline model's sentences were not checked (15 Dec) | The warm-up can now end pressure but never open it; the permission is updated every second and checked again before she speaks; the offline sentences pass the same word check as the Sarvam ones. 7 tests added. Not re-measured on the test set |
| Pressure came back about 6 s after 2 distressed seconds: too short to lock, and forgotten once calm (14 Dec) | One distressed reading now ends pressure for the rest of the call, with no extra handoffs. The old proof checked one reading at a time and missed it; it now tracks what the call has heard. Settings were not re-tested: see [RESULTS.md](RESULTS.md) |
| The small reply model makes things up when its instructions grow (dates, "last call") (13 Dec) | Counted over 40 replies per wording. Telling it not to mention earlier calls, or to use simple words in the tone, made it invent more (10 of 40 against 4), so history is kept out of the prompt and a senior's tone changes pace only. Some invention remains |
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
| No training clip is labelled "stressed" | Made it a research-backed rule: energy above the person's own normal, mood neutral or negative, not angry or distressed (section 4) |
| Tests found Ava asking for a pay day while pressure was closed, and talk-overs replacing the slower resigned tone (15 Dec) | With no day on the table she asks for one only while the action is to carry on (`lucent/closing.py`); a talk-over replaces only the softer tones (`lucent/matrix.py`) |
| Many thresholds had no stated source (15 Dec) | Each was checked against published defaults and papers: only the brief's two are taken from a source, several are consistent with published values, most decision thresholds have none and are called untuned ([JUDGE_QA.md](JUDGE_QA.md) Part 2b) |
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
| Scaling the distressed probability down looked like ~15% false handoffs | Checked on 1,152 fresh calls: ~26% at the 95% bar; a few people decide every number with only 24 validation people (section 14) |
| Equal weight per person (8 Dec) | Retrained: 125 vs 127 false, no gain; the same 3 people still cause a quarter (section 14) |
| Are misread calm clips really "sad"? | CREMA-D listener votes: 10 of 11 are heard as calm, so no. But **56% of CREMA-D "distressed" training clips sound calm to listeners** (section 14) |
| 40% of validation distress calls are built from clips people hear as calm, so the 95% safety bar partly rewards copying bad labels | Measured: every miss of the model trained without them is such a call. Counting safety only on distress people agree with, v1 gets ~15% false handoffs held out. The team decides whether calm-sounding "sad" must count (section 14) |
| Practice calls are acted only; real speech is read as distressed 3× more | OMG natural clips voted neutral/happy: 13–18% of seconds read distressed vs 5% for acted CREMA-D calm. Tried natural calm training data: it lowered the lean but did not separate sad from calm any better (AUC 0.77 → 0.74), so v1 stays (section 14) |
| The live pipeline crashed if the bot script asked for an unknown action name (10 Dec) | Only the reporting line failed; the latch already ignores such requests. Fixed, with a test (`tests/test_pipeline.py`) |
| Training scripts exit with code 127 after finishing, so `&&` chains stopped | Measured from the logs; cause unknown. Steps chained without relying on the exit code |
| Sound tagger gave junk on 3 s windows (a laugh read "sawing"), 9 Dec | It was trained on 10 s clips; padding each 3 s window with silence to 10 s fixed it: crying AUC 0.62 → 0.96 on validation (section 14) |
| Model misses crying (29% of crying calls hand off); a plain crying flag also hands off on children crying (78%), 10 Dec | Hand-labelled all crying clips (half were children), trained a small adult/child/none add-on: children fixed (13%), adult crying caught 73–98%, but 10% of calm calls flagged (mostly one breathy voice). Fresh test of 6 fixes: none passed the pre-set rule; version F (boosted trees on tagger + emotion2vec+, strict cut) adds no false alarms on calm/baby calls and lifts borrower crying 22% → 84%, so it is wired in as a hand-off (11 Dec). Same strict cut on a small neural net did better (borrower crying 94%, still no extra calm/baby hand-offs), so that is what runs now; background adult crying 30% (section 14, 10 Dec night) |
| Sneezes, sniffs and sighs read as angry by our model (21%, 42%, 24% of calls vs 4% for calm speech), 9 Dec | Measured with a rule set beforehand; coughs and throat clears are fine. Fix planned: skip seconds the tagger marks as sneeze/sniff, like silence (section 14) |
| **Live laptop mic (8–9 Dec): v1 read a calm person as distressed (0.8–0.98) for a whole minute and handed off at 7 s** | Not loudness, missing high frequencies or clipping (each tested). Room echo explains only part (calm CREMA-D 0.03 → 0.19 with strong echo). Cause: trained only on acted studio clips. Trial fix: emotion2vec+ large (trained on ~42.5k hours of real speech) as a switchable engine; it read the same minute as neutral ~55 of 63 seconds (section 14) |
| The model heard full-band audio live but was trained on telephone audio (10 Dec) | Live audio now goes through the telephone-line step before the model. False handoffs not re-measured since |
| Faint noise after silence was read as speech (10 Dec) | A minimum loudness of −55 dBFS on top of the noise-floor rule, with a test |
| The latch accepted "poor audio" but the pipeline never reported it; once it did, 2 s of bad audio locked the call (10 Dec) | Short bad patches are skipped with no pressure meanwhile; only 10 s in a row hands off (section 6). The 10 s is not tested yet |
| Two copies of the latch (Python for live calls, TypeScript for scripted calls) could drift apart (10 Dec) | One test feeds both the same readings and fails on any difference (`tests/test_latch_sync.py`) |
| Locking on resigned, sudden calm and silence uses untuned rules (10 Dec) | They are shown and block pressure but do not lock until the team decides (section 6) |
| Ava answered while the borrower was still mid-sentence (10 Dec) | She waits for a full silent second |
| Training features are cut from whole clips, live features from 3 s windows (10 Dec) | `extract_e2v.py --live` cuts them as the live system does. Not yet run on real data, so no result yet |
| The Matrix screen could show rules the live call does not follow (13 Dec) | Both run the same `Matrix` class in `lucent/matrix.py`; the table's numbers are read from the rules' own constants |
| A call could lock while the reply model was still writing a sentence (13 Dec) | The lock is checked again before the line is used, and the line is thrown away. A test locks the call mid-reply |
| The small reply model ignored the tone it was given (13 Dec) | The instruction now says the next reply must show the tone. Better in a six-tone side-by-side, not reliable; speed and handoff do not depend on it |
| The reply model said "Mr. [Borrower's Name]" aloud or made up a name (13 Dec) | Telling it not to did not help (3 of 60 replies before, 4 of 60 after), so names are removed in code: 0 of 60. It can still thank someone for a payment they only promised (1 of 60) |
| A neutral computer voice reads as angry for many seconds (13 Dec) | **Open.** Cause not checked, and not yet tried with people on this version (section 14) |
| "I can pay next month" was sorted as smaller instalments or a call back after the app's real greeting, so the latest date was never offered (13 Dec) | A plain "I can/will pay" with a day is now a promise in code when the model says one of those, or "extension". Found only by running a whole call: the typed test had used another greeting |

## 11. What we report

| Metric | Target |
|---|---|
| CCC (arousal, valence) | report |
| UAR (states) | report |
| Distress recall at 5% false alarms (clips) | report |
| **False-handoff rate (calls) at ≥ 95% recall of audible distress** | **~10%, 12.5% at most** (decided 8 Dec; v1 now ~26%) |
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

**10 Dec:** the false-handoff numbers in this doc (the 11.5% in section 14 included) were measured on 9 Dec, before these changes, not re-tested yet.

## 12. Status (8 Dec)

| Done | Next |
|---|---|
| All data downloaded; Basis Hindi added (training only) | eGeMAPS baseline (classic voice measurements) |
| Split locked, leak checks pass | Stressed and resigned rules on the model's outputs |
| Phone + noise simulator works; 61,977 phone copies made | Simulated calls through the latch (audio in, action out) |
| Safety latch + fuzz tests: 0 rule breaks | Review "haan ji" and collector scripts |
| AI voices tried and dropped (not distinguishable) | Decide who voices the demo call |
| GPU PyTorch; step 3 features: 87,651 WavLM files (17 GB) + audEERING scores | |
| Clip models, 3 seeds each: all ~0.776 on phone audio, stable | |
| Simulated calls; call-trained GRU: memory halves flip-flops and false handoffs | |
| False handoffs diagnosed (8 Dec): timing shortcut removed; 4 model fixes tested, none helped; label noise found; product boundary set (catch *audible* distress) | Operating point: ~26% false handoffs at ≥ 95% audible-distress recall. Target 10% not reached by the model alone |
| | Build the pipeline (audio in, action out), resigned rule; then test whether the resigned rule and a longer-lasting-distress latch cut false handoffs further |

**10 Dec:** the pipeline, the stressed and resigned rules and the call desk are built. Open: re-measure false handoffs with the new rules, test crying, decide whether resigned, sudden calm and silence lock, retrain on live-cut features. Full list: [DELIVERABLES.md](DELIVERABLES.md).

## 13. Where to find things

| File | What |
|---|---|
| [DEMO.md](DEMO.md) | Demo rules (what audio may be played), call scripts |
| [DATASETS.md](DATASETS.md) | Every dataset, the locked split, licences (wins over other files on data) |
| [JUDGE_QA.md](JUDGE_QA.md) | Answers for judges' questions, the 12 research lessons, all sources |
| [Team_ReBased_Lucent_Round1.pdf](Team_ReBased_Lucent_Round1.pdf) | Round 1 abstract as submitted (frozen, not updated) |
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
| `scripts/pca_baseline.py` | Branch `e2v-pca-simple`: emotion2vec+ features averaged per 3 s window, PCA, simple classifiers (grid picked on validation); live engine `--engine e2v-pca` |
| `scripts/make_report.py` | Builds the training/validation report: `docs/report/Lucent_training_report.pdf` + PNG graphs |
| `scripts/extract_basis.py` | Unpacks Basis Global Emotions (Hindi) to WAVs + labels |
| `lucent/latch.py` | Safety latch and action gate |
| `frontend/` (on `main`) | Next.js call desk: scripted calls plus one live line from `scripts/lucent_demo.py`. Its live line shows all 5 states (stressed and resigned are display only). The Home list's escalation bar is the scaled distressed probability |
| `tests/test_latch.py` | Latch tests (needs `pytest` and `hypothesis==6.130.0`; newer Hypothesis is blocked by Windows Application Control on this laptop) |
| `scripts/fuzz_latch.py` | 100,000-call fuzz test |
| `scripts/make_splits.py` rules | [DATASETS.md](DATASETS.md) section 4 |
| `backend/api/` | 10 Dec: the backend service (FastAPI). Replaces `scripts/lucent_demo.py` and its web page |
| `backend/lucent/flags.py` | 10 Dec: poor-audio check, sudden-calm and no-reply flags |
| `backend/lucent/asr.py`, `dialog.py` | 10 Dec: speech recognition and Ava's fixed-line replies |
| `backend/scripts/evaluate.py`, `backend/lucent/metrics.py` | 10 Dec: writes the results table |
| `backend/tests/test_latch_sync.py` | 10 Dec: `latch.py` and `guard.ts` must decide alike |
| [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md), [MODEL.md](MODEL.md), [DEMO.md](DEMO.md), [DELIVERABLES.md](DELIVERABLES.md), [REPORT.md](REPORT.md) | 10 Dec: docs added on `dev/soumil` |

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

**Target (decided 8 Dec): about 1 in 10 calls falsely handed off (1 in 8 at most), with the worse half still catching ≥ 95% of distress.** v1 is at 44% (127/288), so we need about 4× fewer. No setting of the latch or class weights gets there (best at 95% safety = 127), so the model itself has to improve.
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
  - **Replaced (8 Dec evening):** this assumed every acted sad/fear clip is distress the system must catch. That assumption broke (40% of validation distress calls are built from clips listeners hear as calm). Safety is now counted on *audible* distress, and the operating point is set with a distressed-probability scaling factor instead of the latch dials: ~26% false handoffs at ≥ 95% audible-distress recall on 1,152 fresh calls (below, "Operating point").
- Where the 127 come from (diagnosis on this model): 109 happen in the calm opening; 107 are set off by distressed readings (83 only distressed, 24 both), 20 only by unsure readings.
- Who: 22 of 24 people have at least one; the top 3 cause 32 (25%). Those 3 are read as distressed in 37% of their calm seconds, everyone else in 4%. Matches Wagner et al. 2023 (fair across sexes, not across individual speakers). For the other people a few short wrong seconds are enough to trip 2 of 3.
- ~~Next fix: personal baseline~~ **Replaced (8 Dec):** tested two ways. On the model's output: dividing 262 false (worse), subtracting 111. On the features (speaker normalisation, retrained): no gain at the safety bar (26.5% vs v1's 26.1% on fresh calls). Who is speaking explains only 3.6% of feature differences, so a per-person baseline can't remove most false handoffs. Details below.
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
- **Cause check A2: equal weight per person, retrained (`gru_personw_s42` → `calls_gru_personw_s42`, `--person_weight sqrt`).** Each clip is drawn with chance 1/√(that person's clips), so the top 3 people's share of draws drops from 20% to 6%. Clip model best round 24, UAR 0.783 (v1's clip model 0.781). Call model best round 8. Current handoff rule:

| | v1 | Person-weighted |
|---|---|---|
| False handoffs (of 288) | 127 (44%) | 125 (43%) |
| Distress caught, worse half | 97.5% | 95.6% |
| False handoffs from the worst 3 people | 32 | 33 |
| People with zero false handoffs | 2 | 4 |
| "Starts distressed" caught | 141/144 | 142/144 |
| RAVDESS / SUBESCO / CREMA-D / Hindi false rate | 52 / 27 / 44 / 62% | 38 / 31 / 46 / 62% |

  - **No gain: v1 stays.** 2 fewer false handoffs is noise, and safety dropped a little. The few people with many clips are not what drives false handoffs. The same 3 people still cause about a quarter of them.
  - Side note: in this run, round 18 had 105 false at 97% caught, but rounds are picked by per-second UAR (round 8). Same lesson as before: picking rounds by false handoffs at fixed safety is worth testing. To be fair, the pick must be made on one half of the validation people and scored on the other.
- **Cause check A1: label noise (`scripts/check_label_noise.py`, `docs/report/label_noise.json`).** CREMA-D's own crowd votes (voice only) compared with our labels and with v1's readings. No retraining.

| | Result |
|---|---|
| Validation calm clips the model misreads (>50% distressed) | 11, and listeners heard **10 of them as calm** (1 tie) |
| Calm clips listeners heard as sad/fear: model's reading | 13% distressed, same as clips heard as calm (14%) |
| CREMA-D **training** clips labelled distressed that listeners heard as **calm** | **56%** (only 31% heard as sad/fear) |
| CREMA-D training clips labelled calm that listeners heard as sad/fear | 4% |

  - **Ruled out:** the misread calm clips are not "secretly sad" clips. Listeners hear them as calm.
  - **New lead (hypothesis, not tested yet):** the noise is on the other side. More than half of the CREMA-D "distressed" clips we train on sound calm to people. That teaches the model "some calm-sounding voices = distressed", which would push calm callers toward distressed. Research agrees CREMA-D sad is hard to hear from voice alone (audio-only 40.9% overall, sad among the least recognised; Cao et al. 2014). Test: retrain with the CREMA-D distressed clips that listeners heard as calm removed (or down-weighted), then compare false handoffs at worst half ≥ 95%. Needs the GPU (after the person-weight run).
- **Cause check A1, retrained (`gru_noisyout_s42` → `calls_gru_noisyout_s42`, `--exclude data/exclude_heard_calm.txt`).** The state label is dropped from the 981 CREMA-D training clips labelled distressed that listeners heard as calm (arousal/valence kept). Clip model best round 7 (val UAR 0.771; val still has the noisy labels). Call model best round 18. Current rule: 120 false (v1 127), but the worse half catches only 90.7%.
  - **Its misses are the noisy labels (measured):** all 4 distress calls it misses are built from distress clips that listeners mostly heard as calm, and so is v1's 1 miss. **37 of the 92 validation distress calls (40%) are built from such clips.** So our safety bar partly measures "does the model copy labels people disagree with".
  - **Fair comparison (`docs/report/compare_clean_safety.json`):** the distressed reading is scaled by m (0.02–5), m is picked on one half of the people (fewest false with ≥ 95% caught there) and scored on the other half, both ways. "Clean" = calls whose distress clips listeners heard as calm don't count for safety (they still count for false handoffs).

| Held out | v1 | Person-weighted | Speaker-normalised | Noisy clips out |
|---|---|---|---|---|
| False handoffs, safety on all labels | 73 (25%) | 73 (25%) | 70 (24%) | 108 (38%) |
| … worst held-out half caught | 87.7% | 85.2% | 89.7% | 86.4% |
| **False handoffs, safety on clean labels** | **42 (15%)** | 90 (31%) | 65 (23%) | 52 (18%) |
| … worst held-out half caught | 94.6% | 90.9% | 92.1% | **97.9%** |

  - **Replaced the same evening (fresh calls, below): the 15% did not hold; it is ~26%.** Original finding: v1's own readings, with the distressed probability scaled well down (m ≈ 0.03–0.25), get to **about 15% false handoffs held out** (target 10%, limit 12.5%), *if* safety is measured on distress that people actually hear as distress. The 44% headline is mostly (a) the lean that class weights add and (b) the safety bar forcing the model to also flag calm-sounding "distressed" clips.
  - **Not settled:** per half there are only 30–50 distress calls (1 miss = 2–3%); one seed; m sometimes sits at the sweep edge (0.02); the clean filter only covers CREMA-D (the other datasets have no listener votes). v1 vs noisy-clips-out (42 vs 52) is within this noise.
  - **Decided (8 Dec):** distress that listeners hear as calm is a stated limit, not counted as a miss. Quiet borrowers who give up during the call are the resigned rule's job (section 6). From now on the safety bar uses the "clean" count. Still to do: check the resigned rule on these calm-sounding "sad" calls once it's built.
  - Also measured: `train_gru.py` / `train_calls.py` finish their run and then Python exits with code **127**. That is why `&&` chains stopped after step 1 (three times today), not a missing command. Why Python returns 127 is unknown; chain steps with a script that doesn't depend on the exit code.
- **Confirmation on fresh calls: the ~15% did NOT hold (`scripts/confirm_lean.py`, `docs/report/confirm_lean.json`).** 1,152 new practice calls (seeds 1–4: new clip orders, timings, phone conditions; same 24 people). Lean picked on one half of the people using the old 288 calls, scored on the other half using the new calls:

| Fresh calls, held out | False handoffs | Audible distress caught (all / worse half) |
|---|---|---|
| v1, m = 1 (no scaling) | 44% | 98.7% / ≥ 97% |
| v1, m picked on old calls | **15.8%** | 93.9% / **88.3%** (fails the bar) |
| Noisy clips out, m picked on old calls | 12.1% | 93.3% / **89.7%** (fails) |
| v1, smallest m that keeps both halves ≥ 95% (picked on the fresh calls themselves, so optimistic) | **26%** | ≥ 95% |
| Noisy clips out, same | 39% | ≥ 95% |

  - **What's true:** at the safety bar, v1 is at about **26% false handoffs**, not 15%. The 15% came from too few distress calls (30–50 per half) and luck. Scaling helps (44% → ~26%) but doesn't reach the 10% target. The noisy-clips-out model is worse at the bar.
  - **Why the bar fails (measured, m = 0.1):** misses pile up on a few people. One SUBESCO man (M_04) causes 7 of 20 misses (5 of 8 at m = 0.28). False handoffs pile up too: two CREMA-D people account for 41/48 and 25/48 of their calls. SUBESCO has no listener votes, so whether people hear M_04's "sad" as calm is unknown.
  - **Lesson:** with only 24 validation people, a handful of voices decide every number. More calls from the same people don't fix that. Confirming a 10% target needs more *people* (e.g. score on the test people once, at the end, or regroup validation).
- **Operating point (terms and the final comparison, 8 Dec).**
  - *Class weighting:* training counts errors on rarer states more (inverse class frequency). Clip training: angry ×2.14, distressed ×1.35. **Call training: angry ×7.1, distressed ×4.74** (in practice calls most seconds are calm). It makes all three states equally important (best UAR), but it also raises the model's prior for "distressed", so it says distressed more often than the data supports (**prior shift**; Saerens et al. 2002; Tian et al. 2020).
  - *Distressed scaling factor m (post-hoc prior correction):* each second, the distressed probability is multiplied by m and the three probabilities are renormalised to sum to 1. A second counts as distressed only if m × P(distressed) is larger than both other probabilities, i.e. P(distressed) must be at least 1/m times the larger of P(calm) and P(angry). m = 1 changes nothing. Undoing the call model's distressed class weight exactly would be m = 1/4.74 ≈ 0.21, so **the chosen m ≈ 0.28 is close to simply undoing the class weight** (slightly less strict). Seen another way, m is a **decision threshold** on the distressed probability. Rescaling after training and re-weighting during training move along nearly the same trade-off curve (Elkan 2001; our sqrt-weights run agreed), so m is set on validation calls without retraining.
  - *Operating point:* the m we run at. Chosen as the smallest m that keeps **recall of audible distress ≥ 95% in both halves** of the validation people. *Audible distress* = distress calls not built from clips most listeners heard as calm (section 6). *False-handoff rate* = share of calls handed off before any distress.
  - **All five call models at their operating point, 1,152 fresh calls** (`docs/report/confirm_lean.json`; m picked on these same calls, so slightly optimistic):

| Model | m | False-handoff rate |
|---|---|---|
| **v1 (`calls_gru_varied_s42`)** | 0.28 | **26%** |
| Speaker-normalised | 0.09 | 27% |
| Equal weight per person | 0.25 | 34% |
| Noisy CREMA-D labels removed | 0.89 | 39% |
| + natural calm speech (OMG) | 0.40 | 42% |

  - **v1 stays, at m ≈ 0.28: ~26% false handoffs.** None of the four model changes beat it. The target (10%) is not reached by the model alone. m is not final: fix it on validation, check it once on the test people.
- **Cause check C3, retrained: natural calm speech (`gru_omgcalm_s42` → `calls_gru_omgcalm_s42`, `--omg_calm`).** 1,432 OMG training clips whose human majority vote is neutral or happy also train the state head as calm (calm clips 5,823 → 7,255; validation unchanged). Clip model best round 10 (val UAR 0.771), call model best round 18.

| | v1 | + natural calm |
|---|---|---|
| Fresh calls (1,152): false handoffs at ≥ 95% audible distress caught, both halves | **26%** | 42% |
| Fresh calls, m picked on old calls, held out | 15.8% false, 93.9% caught | 21.7% false, 95.3% caught |
| Real speech (OMG val, held-out videos): seconds read distressed, voted neutral / happy | 12.6% / 17.8% | **6.8% / 5.7%** |
| … voted sad | 43.7% | 23.0% |
| **Real speech: telling sad/fear from neutral/happy (AUC, 1 = perfect, 0.5 = chance)** | **0.77** | 0.74 |
| Real calm clips flagged when 80% of real sad clips are flagged | **36%** | 47% |

  - **No gain: v1 stays.** Natural calm data made the model say "distressed" less often on *everything*, sad included, but it did not get better at telling sad from calm, on real speech (0.77 → 0.74) or on practice calls (worse at the bar). That is a prior shift, which we already get without retraining by lowering m.
  - **Why (hypotheses, not tested):** the OMG votes came from people who also saw the face and read the words, so "neutral" labels can be wrong for the voice alone. The calm-only addition also raised the angry/distressed class weights (2.14 → 2.66, 1.35 → 1.68). And the call stage trains only on acted calls, which may undo part of it.
  - **The honest ceiling on real speech, measured:** v1 separates real sad from real calm at AUC 0.77. Catching 80% of real sad clips means flagging about a third of real calm clips (clip by clip, before the latch). That is the voice-only, acted-data limit as it stands.
- **Cause check A3: dataset shortcut ("this corpus usually means distressed").** In training, the distressed share is nearly the same in every acted dataset (CREMA-D 41%, SUBESCO 40%, Hindi Kaggle 40%, RAVDESS 36%). But calm seconds read as distressed in the practice calls differ about 15× between datasets (SUBESCO 1.8%, CREMA-D 6.8%, RAVDESS 11.5%, Hindi Kaggle 26.7%; `compare_call_models.json`). **Ruled out as the explanation for the spread:** the label mix per dataset is flat, so the model can't have learned "dataset X = distressed" from it. The spread itself is still unexplained. Hindi Kaggle has only 2 validation people, so its number is shaky.
- **Cause check C3: natural (not acted) speech (`scripts/check_natural_speech.py`, `docs/report/natural_speech.json`).** v1 reads single clips. The OMG-Emotion validation clips are real YouTube speech, grouped by OMG's human majority vote (those people saw the video, so it's not a voice-only vote).

| Clips | Seconds read distressed |
|---|---|
| Acted calm, SUBESCO / CREMA-D | 1.8% / 4.7% |
| Acted calm, Hindi Kaggle / RAVDESS | 16.5% / 22.1% |
| **Natural, people voted neutral** (175 clips) | **12.6%** |
| **Natural, people voted happy** (119) | **17.8%** |
| Natural, people voted sad (68) | 43.7% |
| Natural, people voted anger (53) | 27.3% |

  - **Found:** on real speech, v1 reads neutral/happy people as distressed 3–4× more often than on acted CREMA-D calm. It still separates sad (44%) from neutral (13%), but much less cleanly than on acted data.
  - **This matters beyond the 127:** the practice calls are built only from acted clips, so 127/288 probably **understates** false handoffs on real calls. Research confirms that models trained on acted emotion degrade on natural speech (Kawaoto et al., RANLP 2025, anger in service calls; Lai et al. 2015: natural speech carries different cues such as disfluencies; EMOVOME 2024: lower scores on spontaneous speech than on RAVDESS).
  - **Why (hypothesis):** the state head has never seen natural calm speech. OMG only trains the arousal/valence head, so "calm" means "acted calm" to the model. Test: add natural-speech clips that people voted neutral/happy as calm training examples (OMG train split; check its licence first, see DATASETS.md), then compare false handoffs on the practice calls and on OMG neutral/happy. Caveat: OMG votes include the face and words, not only the voice.
- Even 2–8% wrong seconds gives 27–44% false handoffs: a call has dozens of calm seconds and 2 bad out of 3 is enough. For the current rule to work, wrong "distressed" seconds on calm people must get close to zero. Noise makes this only a little worse.

### 8–9 Dec night: live mic test, and emotion2vec+ as a trial engine

**What broke.** Sohan spoke calmly into the laptop mic (`scripts/lucent_demo.py --mic --cpu`). v1 read him as distressed from second 6 and handed off at 7 s; over 63 seconds of speech, 61 read distressed (0.8–0.98 after scaling). Audio is saved locally in `data/runs/` (never committed).

**Causes tested** (scripts in the session scratchpad; numbers here):
| Hypothesis | Test | Result |
|---|---|---|
| Too loud (WavLM gets the raw waveform) | His speech was −18.7 dBFS vs CREMA-D calm −28.7. Matched the level | Still 0.78 distressed. Calm CREMA-D also stays calm at −15 dB or +10 dB with clipping. **Ruled out** |
| Missing or extra high frequencies | Cut everything above 4 kHz | Still 0.77. **Ruled out** |
| Clipping | Counted samples above 0.98 | 10 of 164,000. **Ruled out** |
| Room echo (no echo in our training augmentation; MUSAN adds noise only) | Simulated rooms on calm CREMA-D, 14 callers | P(distressed) 0.03 → 0.12 / 0.14 / 0.19 at RT60 0.3 / 0.5 / 0.8 s; handoffs 0 → 1 / 3 / 5 of 14. **Part of the cause, not all of it** |
| Speaker → mic loop | Played calm clips through the laptop speakers | Inconclusive: the mic array removed most of the playback (median −96 dBFS) |
| Acted training data vs a real voice | Same audio through a model trained on real speech (below) | **Main cause** |

Calm validation voices through the same live pipeline: CREMA-D 0.03, RAVDESS 0.06, SUBESCO 0.04, MaSERC 0.11, Hindi Kaggle 0.22 vs Sohan 0.81. Published work reports the same acted → real drop and the same fixes: room echo augmentation, unsupervised domain adaptation, or about an hour of labelled real data (sources in JUDGE_QA.md).

**emotion2vec+ large** (FunASR, Hugging Face `emotion2vec/emotion2vec_plus_large`, fine-tuned on ~42.5k hours of pseudo-labelled real speech). Used unchanged; its 9 labels map to ours: neutral + happy = calm, angry + disgusted = angry, sad + fearful = distressed (surprised / other / unknown dropped, rest renormalised). It scores the last 3 s as a whole: no memory, no arousal/valence. Code: `E2VDetector` in `lucent/pipeline.py`; `--engine e2v-large` in `scripts/lucent_demo.py` and `scripts/run_live_calls.py`; `scripts/rescore_live_calls.py` re-scores saved calls at other m.

| Check | v1 (WavLM + call GRU) | emotion2vec+ large |
|---|---|---|
| Sohan, 63 s calm on the laptop mic | distressed 61 of 63 s, handoff at 7 s | neutral ~55 of 63 s; sad at 29, 40, 51–52, 65–66 s (he said he was tired) |
| Sohan, live demo 9 Dec 00:52, 46 s: calm, then acted angry, then acted scared/intimidated (`data/runs/run_20261209_005202`) | not run | calm 3–27 s and 30–38 s, angry 28–29 s, distressed 39–43 s, handoff at 40 s. **All three matched what he did** (his own report; one person) |
| Speed inside the live demo, laptop CPU | ~200 ms | **669 ms median: over the 500 ms target** (mic, server and page share the CPU). GPU: 46 ms |
| CREMA-D validation clips, calm / angry / distressed read right | n/a | 24/25, 12/13, 24/26 (but CREMA-D may be in its training data: not checked) |
| Speed, 3 s window, laptop CPU | ~340 ms | 415 ms median, 452 max (under 500) |
| m picked on practice calls seed 0 (≥95% audible distress caught, both halves) | 0.28 (picked 8 Dec) | 0.013: it is very sure of itself (often > 0.99), so m must be tiny |
| **Fresh practice calls (seed 1, 288), live pipeline, m picked elsewhere** | **32.6% false handoffs**, 98.5% caught | **14.9% false handoffs**, 96.1% caught (A 95.3%, B 97.1%) |
| Same fresh calls, false handoffs by dataset | CREMA-D 44/168, Hindi 23/24, RAVDESS 19/48, SUBESCO 8/48 | CREMA-D 14/168, **Hindi 24/24**, RAVDESS 0/48, SUBESCO 5/48 |

Notes:
- v1 live on fresh calls (32.6%) is worse than v1 offline on the same calls (22.2%); the live 3 s window is not the same as whole clips.
- emotion2vec+'s validation numbers may be flattering if CREMA-D was in its training data. The fair test is still real voices on the laptop mic, with more than one person.
- **Hindi calm is handed off on every call by both engines** (only 2 Hindi validation people). Open.
- Licence: FunASR model licence v1.1 (credit the source, keep the model name; text says "for reference and learning purposes"; no commercial clause). Worth confirming with the organisers before a sponsor demo. Install: `pip install funasr` but NOT librosa: librosa brings `soxr`, whose DLL Windows Smart App Control blocks, which breaks transformers' WavLM import. `E2VDetector` stubs librosa for FunASR.
- Status: trial engine, switchable. v1 is not changed. The test set is untouched.

### 9 Dec: our GRU on emotion2vec+ features (branch `e2v-features-gru`)

**What.** The same recipe as v1, with emotion2vec+ large in place of WavLM as the feature extractor. `scripts/extract_e2v.py` saves blocks 3 and 5 plus the final output (3 × 1024 numbers, pooled to 0.1 s steps, train and val only; 57 empty OMG train clips skipped, the same ones WavLM skipped). The clip model `gru_e2v_s42` was trained with `LUCENT_FEATS=e2v_large` and train_gru defaults. The call model `calls_e2v_s42` was trained from it with `--timing varied --patience 10`. In the demo: `--engine e2v-gru`.

| Validation (acted clips, same split) | v1 (WavLM) | emotion2vec+ features + our GRU |
|---|---|---|
| Clip model, UAR on phone copies (mean of 3) | 0.781 (round 8) | **0.805** (round 10, 21 min) |
| Call model, per-second UAR | 0.830 (round 2) | **0.886** (round 6, 39 min) |

**Fresh practice calls, live pipeline, GPU** (288 calls per seed; `docs/report/live_calls_e2v-gru_s0.json`, `_s1.json`, `_s0_rescored.json`):

| On seed 1 (m picked on seed 0, except where marked) | m | False handoffs | Audible distress caught (A / B) | Calm-only calls handed off: CREMA-D / Hindi / RAVDESS / SUBESCO |
|---|---|---|---|---|
| v1 | 0.28 | 32.6% | 98.5% (97.1 / 100) | 27/84, 12/12, 10/24, 5/24 |
| emotion2vec+ as downloaded | 0.013 | **14.9%** | 96.1% (95.3 / 97.1) | 9/84, 12/12, 0/24, 3/24 |
| Ours on e2v features, **m from the rule on seed 0** | 2.0 | 30.9% | 97.3% (97.5 / 97.1) | 47/84, 6/12, 4/24, 1/24 |
| Same, m = 0.4 (*picked by looking at seed 1: optimistic*) | 0.4 | 12.5% | 97.6% (97.8 / 97.4) | 21/84, **1/12**, 0/24, 0/24 |
| Same, m = 0.16 (*picked by looking at seed 1: optimistic*) | 0.16 | 8.7% | 95.4% (95.7 / 95.1) | 15/84, 1/12, 0/24, 0/24 |

Notes (confirmed by the numbers above unless marked):
- **Under the honest rule it does not beat emotion2vec+ as downloaded.** The rule (smallest m catching ≥ 95% audible distress in both halves of seed 0) lands at m = 2.0. That is because on seed 0, catches stall at about 93% from m = 0.06 up to m = 1.
- **Why it stalls:** 4 of the 6 distress calls missed on seed 0 at m = 0.4 are one Hindi speaker (k3), whose distress reads calm (mean P(calm) 0.43–0.93 after distress starts). The other 2 are SUBESCO distress-then-calm calls. On seed 1, the 2 misses are both Hindi (k3, k5). With ~45 audible calls per half, one call is 2%, so one speaker can move m a lot.
- **Hindi has flipped.** v1 and emotion2vec+ hand off every Hindi calm call (12/12). This engine hands off 1/12 at m = 0.4, but now misses Hindi distress. Only 2 Hindi validation people, so this is weak evidence either way.
- At lower m the curve looks better than the other two engines (8.7–12.5% false with ≥ 95% caught). But m was chosen while looking at seed 1. A third fresh set is needed to claim it.
- Speed: 48 ms per update on GPU (median; p95 50 ms). **CPU, measured 9 Dec: 702 ms median, 747 ms p95: over the 500 ms target.** 12 practice calls (1,117 s, `run_live_calls.py --engine e2v-gru --cpu --n 12 --seed 9`, 6 threads, nothing else running on the CPU; `docs/report/live_calls_e2v-gru_s9.json`). The large backbone is the cost; the GRU is tiny.
- Not yet tried on a real voice on the laptop mic.

**Seed 2: a third fresh set, scoring fixed before the run** (9 Dec 09:34; the plan was written down before any result came in). Candidate m = 0.4 for this engine; pass = ≤ 12.5% false handoffs and ≥ 95% audible distress caught in both halves. All three engines ran on the same 288 calls (`docs/report/live_calls_*_s2.json`).

| Seed 2 | m | False handoffs | Caught (A / B) | Calm-only calls handed off: CREMA-D / Hindi / RAVDESS / SUBESCO | Pass? |
|---|---|---|---|---|---|
| v1 | 0.28 | 33.0% | 100% (100 / 100) | 25/84, 12/12, 14/24, 7/24 | no |
| emotion2vec+ as downloaded | 0.013 | 14.9% | 98.8% (100 / 97.3) | 9/84, 12/12, 1/24, 2/24 | no (false) |
| **Ours on e2v features** | **0.4** | **11.5%** | **97.9% (98.0 / 97.7)** | 19/84, 5/12, 1/24, 1/24 | **yes** |
| Ours on e2v features, rule m | 2.0 | 25.7% | 100% | 38/84, 8/12, 6/24, 3/24 | no |

- **Ours at m = 0.4 passes on calls it never saw**, and it is the only engine that does. m = 0.4 came from looking at seed 1; seed 2 had no part in choosing it.
- It is close to the line (11.5% vs 12.5%), and one 288-call set has noise of roughly ±2 points (a guess from 33 false handoffs, not measured).
- **10 Dec:** the 11.5% (and the rest of this table) was measured on 9 Dec, before these changes, not re-tested yet.
- Hindi calm moves a lot between sets (1/12 on seed 1, 5/12 on seed 2): too few Hindi people to trust either.
- Lower m looked even better here (m = 0.16: 6.9% false, 97.9% caught). It is not adopted, because that would be picking on seed 2.
- Still acted clips joined into calls. The real test is people on the laptop mic.

**Mic tests, 9 Dec morning (Sohan, `--engine e2v-gru --m 0.4`, runs in `data/runs/`)**
- `run_20261209_105746` (44 s, mostly calm, a few seconds of half-acted anger and distress): calm every second, no handoff. The distressed signal rose to 0.34–0.61 at 22–32 s, when he spoke low, slow and stretched. That matches the usual description of sad speech. Anger never registered (max 0.09).
- `run_20261209_110358` (127 s): a podcast argument played into the mic for ~105 s, then his own voice. Live it read angry from 9 s to 113 s without a break, then **distressed from 114 s, with a handoff at 115 s**. Replaying the saved audio reproduces the live reading exactly.

| Test on the saved audio | Result |
|---|---|
| His own voice (107 s on), memory reset | **calm, every second** |
| Same audio, with the GRU's memory of the podcast | distressed, handoff at 115 s |
| emotion2vec+ as downloaded (no memory), podcast part | calm 95 of 104 s, angry 6, distressed 3 |
| Our GRU, fresh memory, from 20 / 40 / 60 / 80 s into the podcast | calm for the first 5 / 0 / 11 / 8 s, then angry until the slice ends |

- **Confirmed (this recording):** the distress after the podcast comes from the GRU's memory of what came before, not from his voice.
- **Confirmed:** once our GRU reads angry, it stays angry for the rest of the slice. emotion2vec+'s own head calls most of the same seconds calm. Which one is right is unknown: the podcast has no labels.
- **Hypotheses, not tested:** (1) training calls never change speaker, and anger lasts at most 30 s. (2) Half of training calls that go "angry then quieter" are labelled distressed (`angry_distress`), so a drop in energy after anger may be read as distress. (3) Audio played through speakers into the mic is different from a person talking.

**Memory vs no memory vs long-anger retrain, 9 Dec afternoon** (tests for the mic-test hypotheses; judged by rules written before running, `long_prereg.txt` in the scratchpad)
- Long-anger check: new simulated calls, angry 60–120 s then calm 20–40 s, no distress, so every handoff is false (`--timing longcheck`, seed 0). 96 calls = every third of the 288 the current model ran, so all three were scored on the same calls (`docs/report/live_calls_*longcheck_s0.json`, rescored at each m).
- No memory = `--engine e2v-clip`: the clip model `gru_e2v_s42` on each 3 s window, fresh every second.
- Retrained = `calls_e2v_long_s42`: same call model, trained on longer stories (anger up to 120 s, `--timing long`), class weights 1.0 / 2.08 / 6.24.

| False handoffs, long-anger calls | m = 0.1 | m = 0.4 (chosen) | m = 1.0 | Flips per minute |
|---|---|---|---|---|
| **Memory (`calls_e2v_s42`)** | 13.5% | **22.9%** | 35.4% | 2.0 |
| Retrained on long anger | 11.5% | 22.9% | 33.3% | 1.5 |
| No memory | 25.0% | 44.8% | 60.4% | 9.1 |

- **Memory is not the cause of false handoffs after long anger.** Without memory, false handoffs double and the reading flips 4–5× more often. Memory still does the job it was added for on 7 Dec (fewer flips).
- **The retrain fails** its rule ("clearly lower on the long-anger check"): identical at m = 0.4. Its seed 2/3 runs were stopped as no longer able to change the decision.
- **Decision: keep `calls_e2v_s42` with memory, m = 0.4.**
- The live runs used m = 0.28 (the pipeline default); all numbers above are rescored from the saved per-second readings.
- **Open:** 23% of long-anger calls still hand off wrongly (twice the 12.5% target). Not tested yet: whether it happens during the anger (angry clips read as distress) or after the switch to calm.

### 9 Dec, evening: non-speech sounds (sound tagger, and coughs vs our model)
Rules written before running. Validation parts only (`scripts/check_nonspeech.py`, `docs/report/nonspeech_check.json`).

**B. Do coughs etc. fool our model?** 100 VocalSound clips per sound, each dropped into a calm call (12 s of calm CREMA-D speech, then the clip, then 2 s silence), engine calls_e2v_s42 at m = 0.4, clean audio. Counted over the seconds whose window holds the clip. Rule: a problem if bad readings ≥ control + 10 points, or handoffs ≥ control + 5 points.

| Sound | Calls with an angry/distressed reading | Handoffs | Problem? |
|---|---|---|---|
| Calm speech (control) | 4% | 0% | |
| Cough | 11% | 1% | no |
| Throat clearing | 5% | 1% | no |
| Laughter | 2% | 0% | no |
| Sneeze | 21% | 2% | **yes** |
| Sniff | 42% | 4% | **yes** |
| Sigh | 24% | 5% | **yes** |

Mostly read as **angry** (sniff: 77 angry vs 12 distressed seconds). So a skip rule is needed for sneezes and sniffs; sighs are open (a sigh can be a real sign).

**A. Tagger accuracy** (EfficientAT mn10_as, `lucent/tagger.py`). Val clips: Nonspeech7k (crying 267, screaming 96, cough, sneeze, laugh, breath, yawn) and VocalSound (all 6 sounds), plus 300 calm speech clips from val people. AUC = target sound vs every other clip. "Caught" = at the cut-off where ≤ 1% of calm speech clips fire.

| Sound | AUC | Caught at ≤ 1% speech false alarms |
|---|---|---|
| Crying | 0.96 | 96% |
| Screaming | 0.94 | 84% |
| Sigh | 0.87 | 82% |
| Cough | 0.92 | 94% |
| Throat clearing | 0.83 | 91% |
| Sneeze | 0.92 | 94% |
| Laughter | 0.95 | 93% |
| Sniff | 0.86 | 76% |
| Breathing | 0.95 | 96% |

- Pre-set bar for the crying red flag (≥ 50% caught at ≤ 1% speech false alarms): **passed** on validation.
- Bug found and fixed first: fed a bare 3 s window, the tagger gave junk (a laugh read "sawing 1.0"; crying AUC 0.62). Its own code tags 10 s windows; padding the 3 s window with silence to 10 s fixed it (the same laugh reads snicker/chuckle/giggle). Only the fixed run counts.
- Limits: the cut-offs are tiny numbers (crying 0.001) because 7 s of the 10 s input is silence, so they may be fragile; 1% of 300 speech clips is 3 clips; cut-offs were picked and scored on the same clips (optimistic); clean audio, calm speech only. Not yet checked: phone-quality audio, angry and distressed speech, whole practice calls. The test parts are kept for the locked test.
- Wired in (9 Dec): `--tags` on `scripts/lucent_demo.py` runs the tagger on the same 3 s window and shows "sounds heard" (display only; `CRY_CUT = None`, so no red flag yet). Cost measured: 27 ms per window on GPU, 95 ms on the laptop CPU (on top of the 702 ms CPU engine). End-to-end check on one made-up call (calm speech + a sniff): the sniff seconds showed sneeze/breathing, and two of them read angry: the case the skip rule is for.

**A2. Which sounds get mixed up (10 Dec)** (same val clips and cut-offs; `docs/report/tagger_confusion.json`, script in the session scratchpad). "Top" = the sound with the highest score relative to its cut-off, as the dashboard ranks them.

| True sound | Tagger's top answer |
|---|---|
| Crying (267) | crying 70%, laughter 8%, sneeze 7% |
| Screaming (96) | screaming 81%, nothing 13% |
| Sigh (309) | sigh 49%, **breathing 21%**, sneeze 8% |
| Cough (405) | cough 88% |
| Throat clearing (308) | **cough 61%**, throat clearing 25% |
| Sneeze (340) | sneeze 84%, cough 7% |
| Laughter (482) | laughter 61%, **cough 22%**, crying 8% |
| **Sniff (310)** | **sneeze 65%**, breathing 10%, sniff 6% |
| Breathing (247) | breathing 44%, **sigh 30%, sniff 23%** |
| Calm speech (300) | nothing 95% |

- **The tagger tells "a non-speech sound" from speech well, but often names the wrong sound.** Sniffs come out as sneezes; throat clears as coughs; breathing as sigh or sniff.
- At these low cut-offs several sounds fire on the same clip (sniff clips: sneeze fires on 87%, breathing 78%, sniff 76%).
- **Effect on the planned skip rule (skip if sneeze or sniff fires):** it would catch sniffs mainly through "sneeze", but it would also skip at least 94% of breathing clips, at least 56% of sigh clips and at least 31% of crying clips (lower bounds: the larger of the two columns). Skipping sighs and crying would hide possible distress signs, so the rule as written is not safe. Treat the tagger as "non-speech or not", plus crying and screaming (named right 70–81%), rather than trusting the exact name. Not yet tested: a rule built that way.
- How sure each named sound is (top answer; "right when shown" depends on this test's mix of sounds, which is far more non-speech than a real call): crying found 70%, right when shown 70% (wrong ones mostly laughs 37, sniffs 17); screaming 81% / 57%; sigh 49% / 63% (wrong ones mostly breathing 75). On calm speech the top answer is crying 0.3% (1 of 300), screaming 0.7%, sigh 0.7%.
- **Speech vs non-speech is the reliable part:** 88–99% of each non-speech sound sets off some sound (screaming lowest, 88%), against 5.3% of calm speech clips.
- **Dashboard rule from 10 Dec (`SoundTagger.heard`, display only):** one label per window: the strongest sound if it is crying, screaming or sigh, else "non-speech sound". Showing every sound above its cut-off was tried first and dropped: crying fires on 55% of sniffs and 65% of laughs at these cut-offs, and showed on 3 of 4 sample sniffs. `SHOW_CUTS` now holds the exact cut-offs (sniff's was rounded to 0 and so never showed).
- **Does our model already catch crying and screaming? (10 Dec, Part B setup with Nonspeech7k val clips in place of VocalSound: 100 crying, 96 screaming, calls_e2v_s42 at m = 0.4, clean)** Crying: 9% of calls read angry/distressed, **5% handed off**; 346 of 364 crying seconds read calm. Screaming: 48% read angry/distressed, **26% handed off**. Control (calm speech): 4% / 0%. So our model mostly misses crying: a real gap the tagger could fill. Limit: what kind of crying Nonspeech7k holds (adult or child) was not checked.
- **The same warning applies to the crying red flag** (`CRY_CUT`, off): a plain "crying score ≥ cut-off" rule would fire on most sniffs and laughs. If it is switched on, it should use "crying is the strongest sound", and be checked on phone audio and whole calls first.

Graphs for all of this: `docs/report/Lucent_training_report.pdf` (`scripts/make_report.py`).

### 10 Dec, night: crying in calls (hand labels, baby filter, crying add-on; branch `tagger-crying`)
**Decision (Sohan, 10 Dec):** crying is the one weak spot worth fixing now; the others (Hindi calm misread, calm-sounding sadness, long anger, sniffs/sighs, screaming, CPU speed) stay as written-down limits in the report. Adult crying counts as distress **wherever it is heard** (borrower or background); a child crying never does (no borrower is a child).

**Hand labels.** Sohan listened to all 1,791 train + val Nonspeech7k "crying" clips (locked test clips not served) in 128 source recordings: adult crying 791 (54 recordings; one recording is 376 of them, the same person repeated), child crying 815 (59), subtle crying, could be a deep breath or half-laugh, 124 ("unsure", reported separately, never a headline), not crying 36, 2 recordings dropped (crying caused by someone shouting in the background). Child labels are the most confident; men's crying was hard to tell from laughing. Labels: `data/listen_crying/labels.csv` and `notes.txt` (git-ignored). So almost half of the earlier "crying" test clips were children, and the earlier "346 of 364 crying seconds read calm" mixed adult misses with children.

**Single clips:** "baby cry > crying" calls 88% of adult crying "baby"; a baby-cry score cut of 0.2 (picked on train clips) keeps 96% of adult val clips as adult and catches 89% of child val clips (val clips share recordings with train: clip-level split).

**Simulated calls, first test** (rules written first: `data/cry_calls_test/prereg.txt`). 100 calls per type, calm neutral CREMA-D val speech (happy clips removed: a happy "It's eleven o'clock" sounded like shouting) with Sohan-labelled val crying mixed in; emotion model calls_e2v_s42 at m = 0.4, clean audio. Handoff rate:

| Call type | Should | Model now | + crying flag (crying ≥ 0.00133, 2 s in a row) | + flag, baby-cry > 0.2 ignored | Crying add-on |
|---|---|---|---|---|---|
| Calm only | no | 3% | 4% | 4% | **10%** |
| Child crying, background | no | 5% | 96% | **78%** | **13%** |
| Child crying, loud | no | 13% | 99% | **56%** | **18%** |
| Adult crying, background | yes | 3% | 80% | 76% | 73% |
| Borrower cries | yes | **29%** | 100% | 100% | 98% |
| Child, then borrower cries | yes | 32% | 100% | 100% | 92% |
| Subtle crying (report only) | — | 10% | 98% | 98% | 95% |

- **The crying gap is real:** the model alone hands off only 29% of calls where the borrower cries.
- The baby filter that worked on single clips fails in calls (hypothesis, not tested: under a voice the baby-cry score drops below 0.2 while crying stays high).
- **Crying add-on:** logistic regression on the tagger's 527 log scores, 3 classes (adult / child / none), trained on mixed 3 s windows (CREMA-D train speech + crying from the 19 adult / 25 child recordings with no val clip, random loudness −20 to +5 dB and position; "none" includes laughs, sighs, sniffs, coughs, breaths). It sees one window, never the time in the call. Check split by recording: adult 70%, child 91%, none 90% right.
- It fixes the children (child seconds called adult: 1.8%) but **fails the pre-set rule** on calm calls: 10% vs a limit of 8%. 6 of the 7 wrong calm calls are one male val speaker (1017), whose normal voice the add-on reads as crying. It also leans on odd classes ("pant", "steam whistle"), a sign of too little data.
- No threshold was changed after these results. A **fresh test** (350 new calls, rules in `data/cry_calls_fresh/prereg.txt`) compares four versions: the add-on as is, + own-normal-voice baseline, + emotion2vec features, both; model type picked on training windows only. Note: a per-person baseline did not help the emotion model on 8 Dec (above), so expectations are low. Two more versions were added before scoring: E (cleaner training windows) and F (E with a strict cut: the 99th percentile of the add-on's score on "no crying" training windows, which came out at 0.998). The model type was boosted trees, the best of three on training windows (logistic regression, small neural net, boosted trees).
- **Result (scored once, 11 Dec): no version passes the pre-set rule.** Handoff rate per call type (R0 = model alone):

  | Call type | R0 | A | B | C | D | E | F |
  |---|---|---|---|---|---|---|---|
  | calm only | 0% | 6% | 6% | 4% | 4% | 4% | 0% |
  | baby in background | 6% | 24% | 22% | 20% | 18% | 20% | 6% |
  | adult crying in background | 2% | 72% | 64% | 72% | 68% | 74% | 38% |
  | borrower cries | 22% | 96% | 96% | 98% | 98% | 100% | 84% |
  | loud baby | 10% | 18% | 16% | 14% | 14% | 14% | 10% |
  | baby, then borrower cries | 34% | 90% | 88% | 92% | 90% | 92% | 72% |
  | borrower cries quietly | 10% | 86% | 86% | 92% | 92% | 88% | 60% |

  A–E catch adult crying but still hand off 14–24% of baby calls (limit 5%). F adds **no** false alarms over the model alone (0/6/10% = R0 exactly) and lifts borrower crying from 22% to 84%, but catches background adult crying only 38% (needs 50%). Note: the model alone already breaks the 5% limit on baby calls (6% and 10%), so that part of the rule could not be met by any add-on. The rule is not changed after the fact. Version F is the only one that adds catches at no extra false-alarm cost on these calls.
- **Decision (Sohan, 11 Dec): F is wired in as a hand-off**, on branch `tagger-crying`, knowing it missed the pre-set bar on background adult crying. Code: `lucent/cry_addon.py` (the add-on), `lucent/pipeline.py` (`Call(det, tagger, cry)`: P(adult crying) over the cut in 2 speaking seconds in a row → red flag "crying", which closes the latch; it reuses the emotion model's emotion2vec+ pass, so the only extra cost is the boosted trees), `scripts/lucent_demo.py` (on with `--tags` and an emotion2vec+ GRU engine). Training: `scripts/cry_addon_data.py` builds the windows, `scripts/train_cry_addon.py` fits and saves `models/cry_addon/` (git-ignored; cut 0.9976, same as in the test). Check: 35 fresh calls (5 per type) run through the live pipeline gave the same hand-off decision as the test score on 35 of 35.
- **11 Dec: trees or the strict cut?** Logistic regression (G) and the small neural net (H) were trained exactly like F, with the same kind of strict cut (99th percentile on "none" training windows: 0.986 and 0.987). Rule written first (`prereg.txt` addendum): switch only if a model hands off no more calm/baby calls than F and more borrower-crying calls. Scored on the same 350 calls (already seen for F, so a comparison, not a fresh test):

  | Call type | Model alone | F (trees) | G (log. regression) | H (small net) |
  |---|---|---|---|---|
  | calm only | 0% | 0% | 0% | 0% |
  | baby in background | 6% | 6% | 6% | 6% |
  | loud baby | 10% | 10% | 10% | 10% |
  | borrower cries | 22% | 84% | 82% | **94%** |
  | baby, then borrower cries | 34% | 72% | 80% | **88%** |
  | borrower cries quietly | 10% | 60% | 56% | **66%** |
  | adult crying in background | 2% | 38% | 34% | 30% |

  The strict cut did the main work: all three add no hand-offs on calm or baby calls. The small net catches 32 more of the 150 borrower-crying calls than F, so **the add-on now uses the small net** (`lucent/cry_addon.py`; trains in under a minute instead of ~40). Live check again 35 of 35 the same as offline. Background adult crying (30%) was a bonus, not the target (Sohan, 11 Dec): the target is the borrower crying.
- Limits: simulated calls only (50 per type, so "no extra false alarms" means within a few points, up to ~7%); the small net was picked on calls already looked at, so its lead may be slightly flattering; adult crying in the background is caught only 30%.
- Fallback if nothing passes: crying triggers "slow down" (a wrong slow-down costs little) or stays display only.
- Limits: the crying is a different person from the talker; acted CREMA-D sentences; clean audio, no phone or TV audio; val crying from 31 adult / 33 child recordings, so clips repeat.

### 10 Dec: PCA + simple classifiers instead of the GRU (branch `e2v-pca-simple`)

**Question.** Does the GRU earn its place, or does a plain classifier on the same emotion2vec+ features do as well?

**What.** `scripts/pca_baseline.py`: each 3 s window's 0.1 s steps (3 layers x 1024) averaged over time into one 3,072-number vector, then StandardScaler, PCA and a classifier. Train: one random 3 s window per training clip and per version (clean + 2 phone copies), 38,586 windows. Validation: every 3 s window 1 s apart, clip answer = mean of window probabilities (the same scoring as `train_gru.evaluate`). Grid picked on validation phone mean only: PCA 16/32/64/128/256/512 x logistic regression (C 0.01/0.1/1, balanced) / LDA (equal priors) / kNN-15. Test set not loaded. 8.8 min on CPU. `docs/report/pca_e2v_results.json`, model `models/pca_e2v/`.

| Validation (acted clips, same split) | GRU on e2v features (`gru_e2v_s42`) | Best PCA (512 dims, logistic regression C = 0.01) | Logistic regression, no PCA (reference) |
|---|---|---|---|
| UAR, phone mean of 3 | **0.805** | 0.766 | 0.773 |
| Mobile line, no noise / 20 dB / 10 dB | **0.825 / 0.816 / 0.775** | 0.784 / 0.773 / 0.740 | |
| Clean | **0.899** | 0.893 | 0.898 |
| Calm recall at 20 dB (calm misread drives false handoffs) | **0.801** | 0.768 | |
| CCC arousal / valence at 20 dB | **0.892 / 0.663** | 0.859 / 0.482 (ridge regression) | |

Notes (from the numbers above):
- **The GRU is better by 0.04 UAR on phone audio**, and the gap grows with phone damage (clean −0.006, 10 dB −0.035). On clean audio they are about level.
- **PCA itself does not help:** more dimensions always scored higher (16 → 512: 0.722 → 0.766, still rising at the edge of the grid), and no PCA at all scored highest (0.773). So the linear model is limited by the averaging, not by too many numbers.
- Logistic regression beat LDA and kNN at every size. C barely mattered.
- Valence is much weaker (CCC 0.48 vs 0.66). Valence feeds the "resigned" rule.
- Hypothesis, not tested: the gap comes from averaging over the window, which throws away how the voice changes within those 3 s; the GRU reads the steps in order.
- Not yet run: practice calls through the live pipeline. That is the test that decides; validation UAR on acted clips is only a first gate. Plan below. Smoke test (one practice call, GPU): the engine runs, 43 ms per update median (e2v GRU: 48 ms); CPU not measured.

**Final comparison: plan written BEFORE the run (10 Dec, not run yet; overnight).** GRU vs LSTM vs PCA + logistic regression vs logistic regression, all on emotion2vec+ features.

- **Why clip scores can't decide it:** each acted clip is ~3 s of one emotion, so memory has nothing to track (on WavLM features GRU, LSTM and no memory tied, 7 Dec). Memory's job is the call: not handing off on one odd second after minutes of calm. Only practice calls test that.
- **Hypothesis (not tested):** the two models with memory (GRU, LSTM) have fewer false handoffs than the two without (PCA + logistic regression, logistic regression), at the same ≥ 95% distress caught. GRU and LSTM about level.
- **What each gets:** GRU = existing `gru_e2v_s42` → `calls_e2v_s42`. LSTM = the same recipe with `--cell lstm` (`lstm_e2v_s42` → `calls_e2v_lstm_s42`, `--timing varied --patience 10`). PCA (`models/pca_e2v`) and logistic regression (`models/lr_e2v`, no PCA, C 0.01) are trained on clips only. They have no memory, so there is nothing to train on calls; that difference is what is being tested. Live engines: `--engine e2v-gru [--model calls_e2v_lstm_s42]`, `e2v-pca`, `e2v-lr`.
- **Rule (fixed now):** each model's m = smallest m catching ≥ 95% of audible distress in both halves of the **seed 0** calls (the GRU's is 2.0, already on file). Final numbers on **seed 3** calls at that m. Seed 3 has never been run by any engine. Pass = ≤ 12.5% false handoffs and ≥ 95% caught in both halves. The GRU is also shown at m = 0.4 (in use).
- **Limit:** seed 3 is new calls but the same 24 validation people as seeds 0–2, so it is not a new-people test (that is the locked test).
- One seed per model (no repeats): differences of ~2 points in false handoffs may be noise.
- Run: `scripts/final_compare.ps1` (one job at a time, ~2.5 h estimate, mostly LSTM training); table: `scripts/final_table.py` → `docs/report/final_compare.json`.
- All four models read the same emotion2vec+ numbers, so each call set goes through emotion2vec+ once and every model reads that pass (`run_live_calls.py --shared`). Checked on 2 seed-0 calls (GRU and PCA): readings identical to running each model alone (largest difference 0.0). Speed is therefore not measured per model in this run (GRU 48 ms, PCA 43 ms per update on GPU, measured earlier; emotion2vec+ is nearly all of it).
- Checked before the run (10 Dec): every script compiles; the table script reads the GRU's seed-0 m as 2.0 (matches above); a tiny LSTM clip and call training ran and the live engine read a whole seed-3 call with the LSTM (throwaway models, deleted). Not checked: the logistic regression save step (`pca_baseline.py --nopca`), which only runs as part of the chain.
- **11 Dec: moved to the team's layout (branch `crying-addon`, from `main`).** Code now in `backend/lucent/cry_addon.py` and `backend/lucent/pipeline.py`; the API's live runner and sessions turn it on when `models/cry_addon/` is there. On `main` the emotion model hears a telephone-line copy of the window; the add-on keeps reading the unfiltered window, as in its training and test. Check on 35 test calls (5 per type) in `main`'s pipeline: add-on scores match the test within 0.0012 where the speaking seconds line up (22 of 35 calls; `main` drops one or two seconds in the others), the add-on's own flag agrees on 34 of 35 (one quiet-crying call lost its 2-in-a-row run to a dropped second), and it adds no hand-offs on calm or baby calls.

### 10 Dec: safety rules changed, code checks only
- No training and no new accuracy or false-handoff measurement. Every false-handoff number above was measured on 9 Dec, before these changes, not re-tested yet.
- Checks run after the rule changes: 83 backend tests, including the latch property tests and the `latch.py` / `guard.ts` comparison; 60 desk tests, type check and build; the fuzz test (100,000 calls, 31.7 million readings, all 6 rules held).
- Latency per update on this laptop's CPU, measured earlier on 10 Dec: about 200–320 ms with emotion2vec+ base (target 500 ms). emotion2vec+ large stays at 702 ms (9 Dec).

### 13 Dec: the minimal demo on a Mac (no training)
- No model or threshold changed. Moving the model code into `lucent/model.py` gave exactly the same output for both engines on a fixed clip of about 15 s.
- Latency per update with the GRU engine on this Mac's CPU, with the browser, Whisper and Ollama also loaded: median 166 ms, 95th 186 ms, slowest 199 ms over 28 s of non-stop speech (target 500 ms). It was 702 ms on the 9 Dec laptop. The Mac's GPU took 60 ms on a synthetic tone; not used, as the CPU is enough.
- Ava starts to answer about 1 to 2 s after the borrower stops.
- **Warning, macOS computer voice, not a person:** neutral sentences read as calm at first, then often as angry, up to 0.94. A quiet, flat ending read as angry, not resigned. Two recordings of one sentence gave 0.66 and 0.14 for angry in the same second. No computer voice read as distressed, so that handoff was tested with a stand-in model only.

### 13 Dec: sorting words into tickets (no training)
`qwen2.5:1.5b` names the ticket type and copies the words for a day; `lucent/tickets.py` turns them into a date. This never touches the scores, the tone or the handoff.

| 40 new sentences, run once | Result |
|---|---|
| Type right | **33 of 40 (82.5%)**; our bar was 80%, so the model stays instead of word rules |
| Closing date right (pay by date, call back) | 12 of 12 |
| Time | 0.27 s each on this Mac |

- The prompt was settled on 29 other sentences (26 right). The 40 were written before the prompt and not used to change it. Run again with `python -m tests.ticket_sentences` in `backend/`; write new sentences before changing the prompt.
- The 7 misses: two promises taken as extensions ("tonight once I get home", "by the end of this month"), two questions taken as tickets ("Who am I speaking to?", "What happens if I am late?"), "anybody from the bank I can talk to" as wrong person, a closed shop as a dispute, and "I did the transfer two days ago" as a promise.
- That is why Ava reads the ticket back and waits for a yes before saving it.
- Added later that day, after "Hello, who is this?" was read back as a wrong number in a test call: a question only becomes a ticket if it asks for something (a callback, a person, more time, smaller instalments). The same 40 then gave 34, but they are no longer unseen for this rule, so **33 is the number to quote**.
- **Limits:** we wrote the sentences ourselves, in English, and typed them. Real speech through Whisper, and Hindi, will do worse. 40 sentences is a small sample: the true figure could be roughly 68% to 91%.

### 13 Dec: the call flow graph, whole calls with computer voices (no training)
The real GRU, Whisper `base` and Ollama, with the Mac's voices as the borrower, run through the API (not the browser or a mic). Each said "I can pay next month".

| Voice | Heard as | Read as | What Ava did |
|---|---|---|---|
| Samantha | correct | calm | Offered the latest date; "yes" saved a pay-by ticket for it; "no" read back an extension |
| Daniel | correct | angry | Offered no date; read back an extension |
| Aman | "I can **feel** next month" | calm | Read back a call back; the read-back is what catches this |

- One run, three computer voices: this shows the path works, not how often.
- The rule for "I can pay" (challenges table) left the 40-sentence score unchanged: 34 of 40, dates 12 of 12.
- Twice a whole "yes" gave Ava no line to say (Whisper heard nothing, or no turn was picked up). Cause not checked. It did not happen in four calls in the browser the same day.
- In the browser, the reply model answered three different questions with the same line. It is not the graph: the model is never shown the greeting. With the greeting in its history, repeats went from 3 to 0 in 12 replies. Not changed yet.

## 15. Built on `dev/soumil` (10 Dec)

| What | Details |
|---|---|
| Layout | `backend/`, `frontend/`, `docs/` |
| Call desk | Next.js app: Home, Live console, Promises, Borrower, **Dev** (every pipeline stage live) and **Talk** (speak with Ava) |
| Backend service | FastAPI in `backend/api/`, with Docker files (Docker not tried yet) |
| Voice conversation | Whisper hears the words; they only choose Ava's line and never reach the model or the latch. "Pressure more" can be refused |
| Ava's voice | Fixed lines made beforehand with Kokoro-82M |
| Safety and input | Vulnerable flag, telephone-line step, loudness floor, poor-audio rule, sudden-calm and no-reply flags |
| Sound tagger | Shows sounds heard. The plain crying flag stays off; the crying add-on (adult crying only, 11 Dec, section 14) hands off when its model is there |
| Evaluation | `evaluate.py` writes the results table; test split only with `--final`. Not run on the test split |

Not built yet: [DELIVERABLES.md](DELIVERABLES.md#features-not-built-yet).

## 16. Built on `demo/soumil` (13 Dec)

A small version that shows one idea: the voice alone changes the agent's tone, or hands the call to a person. Details: [SPEC-demo.md](SPEC-demo.md), [ARCHITECTURE.md](ARCHITECTURE.md).

| What | Decision |
|---|---|
| Screens | Chats (first page: two samples, three borrowers to call), Tickets, Talk (the Hindi and English call screen), Matrix, Dev. The call desk, promises, borrower pages and scripted calls are in the full version (commit `4b29ad2`) |
| Agent's words | A small free model on Ollama (`qwen2.5:1.5b`), in English. It replaces the fixed lines. It never decides anything |
| Agent's voice | The browser's own speech, because it has a speed setting |
| Tone | New: each decision also gives a tone and a speed (`lucent/matrix.py`). One distressed or unsure second, before the one that locks, gets a slower, reassuring tone |
| Five scores | Stressed and resigned now show how close their rule is to firing (0.5 = fires). Display only |
| Handoff by words | Removed: saying "let me talk to a person" does nothing. A button does it, so that words never decide |
| Failures | A lost connection or a failed reply model hands the call to a person |
| Saving | Postgres in Docker, six tables, live calls and tickets only, never audio |
| Tickets | Every call ends in one, new or updated. Ava reads it back, waits for a plain yes, gives its number and ends the call, so fewer calls need a person. The latch was not loosened for this |
| Turn flow | 13 Dec: a LangGraph graph (`lucent/flow.py`), taken in shape from `origin/langgraph-flow`. A latest pay date is offered once, and a call going in circles gets a ticket for a person, never a handoff |
| What the words are for | Ava's replies and the tickets. Nothing else: the emotion model and the matrix never get them. One indirect link was found and cut on 13 Dec: silence was counted only after a line of Ava's with a "?" in it, and her line depends on the words. It now counts after every line |
| Brought back from `main` | 13 Dec: a handoff popup and banner, the allowed actions, a graph of the voice over time, turns, update time, red flags, a vulnerable borrower switch (since replaced by the profile) and an ethics note rewritten for this branch. Screens only; the one backend change is that a new call also returns the borrower and amount. Tried with a synthetic tone, not yet a real voice |
| Borrower profiles | 13 Dec: three made-up borrowers, seeded in Postgres. The profile is a second input to the matrix (pace, firmness, latest date, an early handoff for HNI). It never changes a score, opens pressure earlier or locks later, and `latch.py` is unchanged |
| Early handoff for HNI | **Switched off on 14 Dec** (`HNI_ON = False`). As built: 8 speaking seconds in a row stressed, angry, resigned, distressed or unsure. The number is a starting value, not tested with a real voice; a neutral voice often reads as angry, so it may fire too soon |

**14 Dec, before the finals:** one distressed reading ends pressure for the rest of the call (`latch.py`), Ava then offers no latest date, a recorded take can be played on the Dev page, and the screens' rule texts were brought up to date. We submit `demo/soumil`, keep the newer settings and report the 12 Dec test as what it is ([RESULTS.md](RESULTS.md)).

### Decisions, 14 Dec

| Decision | Chosen | Instead of | Why, and the cost |
|---|---|---|---|
| Which settings to submit | Keep the newer ones (m = 0.4 → 0.7, 3 of 5, 5 calm) and say the test is for the old ones | Going back to the 12 Dec settings, which have test numbers | The newer ones behaved better tried by voice. Cost: the demo's error rates are unknown |
| What follows one distressed reading | No pressure and no latest date for the rest of the call | A 30 s pause; or locking to a person, which adds handoffs | The brief says no input may lead to escalation once distress is detected. Cost: a calm speaker misread once loses pressure for the whole call; not measured |
| Which branch | `demo/soumil` | `langgraph-flow`, which has the test scripts | It is the system we show. Cost: numbers are reproduced from commit `e8f7b1e`, not from this branch |
| Test scripts | Point to `e8f7b1e` | Copying them into `demo/soumil` | Run here they would apply different rules and print different numbers |
| Screens and the distress rule | The backend says whether distress was heard (`trace.latch.distress_heard`) | The screen working it out from the readings | One place for the rule, so the screen cannot drift from the latch |

## 17. Next version: changes on `next-version` (not in the demo)

Decided 15 Dec: the demo keeps every value as it is. These are changes to try afterwards, one at a time, each tested before it is kept. The new numbers are our judgement, informed by the sources in [JUDGE_QA.md](JUDGE_QA.md) Part 2b; none is a sourced setting. Rows marked **Built** are in the code on this branch (15 Dec) with automated tests; none has been tried on a real microphone, phone or Hindi call, so "check before keeping" still applies to every one. Never tune on the test split.

### Changes with a suggested value

| Value | Demo now | Next version | Why | Where | Check before keeping |
|---|---|---|---|---|---|
| Audio kept before an interruption | 0.5 s (about 0.2 s before speech starts) | **Built: 0.6 s.** Try 0.8 s if first words are still clipped | Published lead-ins are 0.3 s (OpenAI) and 0.5 s (LiveKit) before speech | `KEPT_PIECES` in `frontend/src/lib/dev/mic.ts`; `KEEP_FRAMES` in `backend/phone/__main__.py` | First words are no longer clipped, and Ava's own voice does not get through |
| Speed of the "persistent" tone | 1.1 | **Built: 1.0** (the wording already asks her to be more persistent) | No evidence that faster collecting helps | `PERSISTENT` in `backend/lucent/matrix.py` | Tests pass; listen to it |
| Drop that counts as "sudden calm" | 8 dB | **Built: 5 dB** | Irritated phone speech was about 4.3 dB above neutral (Laukka 2011) | `DROP_DB` in `backend/lucent/flags.py` | False flags on calm calls; it only blocks pressure |
| Wait before Ava replies | about 0.9 to 1.8 s (from the code, not timed) | **Not built:** time it first. 0.6 to 0.8 s, only if calls feel slow | Published defaults are about 0.5 to 0.6 s. Cost: more cutting into pauses | Start the reply from the 0.5 s quiet run (`TURN_PAUSE_S`), not from a whole silent second | Time it first; count replies that cut the borrower off |
| Second "are you there" line | Same line twice | **Built:** reworded | Google's conversation design advises rephrasing | The silence prompt in `backend/api/app.py` | Listen to it |

The default interruption level (RMS 900) now moves with the borrower's voice; see the microphone table below.

### Screen

| Problem | Demo now | Next version | Where | Check before keeping |
|---|---|---|---|---|
| When Ava only thanks the borrower because pressure is closed, the Talk screen's call chart lights "Ask again" (seen 15 Dec, cosmetic) | No box for a thank-you | **Built:** nothing new lights | The call chart on the Talk screen | The chart matches what she said |

### Tests

Each built change has its own tests on this branch (`backend/tests/`, `frontend/tests/`). On 15 Dec: 621 backend and 14 browser tests passed. The values without a source (below), Sarvam's code-mix mode, the reply language mix and the measurements on real audio are not built: they need data or a decision.

### No source yet: set from data before changing

| Values | How to set them | Data needed |
|---|---|---|
| 3 of 5 lock, 50% and 70% confidence, m = 0.7 | Sweep on validation calls; pick the fastest detection within a fixed false-handoff budget. Check the confidence scores are calibrated first | Validation calls we already hold (mostly acted) |
| 3 / 20 / 20 / 10 / 60 s ladder, 10 s of poor audio | Ask experienced collectors where they would slow down or transfer | Real borrower calls from a lender |
| Credibility points | Fit against promises kept | Call outcomes from a lender |
| Stressed and resigned steps, 6 s baseline | False alarms on calm calls | Calm validation calls |
| 1 s of speech within 3 s, 2 talk-overs in 60 s | Measure interruptions against "haan" and coughs | Two-channel conversations, such as CANDOR (needs access) |
| Noise floor (-45, +6, -55 dB), echo guard 0.3 s | Record on the demo hardware | Our own consented recordings |

### Mixed Hindi and English

The demo's toggle sets the language Ava speaks and the hint sent to speech-to-text. It does not reach the voice analysis. A borrower can mix the two, but mixed-language calls are **not tested**.

| Part | Demo now | Next version | Check before keeping |
|---|---|---|---|
| Speech-to-text (Sarvam) | `mode=transcribe` with `hi-IN` or `en-IN` (`backend/lucent/sarvam.py`) | Try Sarvam's [code-mix mode](https://docs.sarvam.ai/api/getting-started/models/saaras). Its pages disagree on whether `saaras:v3` is still the current model; check first | Mixed sentences are transcribed and sorted into the right reply type |
| Ava's reply | The chosen language only | Decide whether she should answer in the same mix | Fixed lines and the voice still sound right |
| Offline and phone | The local speech-to-text and the phone call are fixed to English (`backend/lucent/asr.py`, `backend/phone/__main__.py`) | **Built:** `python -m phone --lang hi` (the Mac's Lekha voice), and Whisper takes over in the call's language when Sarvam cannot be reached. The fully offline Ava still speaks English only. | A Hindi call works on each |
| Voice analysis | Calm Hindi is often read as distressed; mixed speech not measured | Measure on calm mixed-language recordings | False handoffs on calm calls |

### A sensitive or loud microphone

Tested 15 Dec on two computer-generated voices (`say`, one English, one Hindi), so it says nothing about real rooms. The same speech from 10 dB quieter to 10 dB louder than a normal level (-30 dBFS) scored the same: the encoder evens out the loudness of each window before it listens (`backend/lucent/model.py`). So an average-volume "yelling" rule is not needed for the model's reading. At 20 and 30 dB louder the audio clipped, was rejected as poor, and the call handed off after about 10 s. At 20 dB quieter the English take lost two seconds of speech and locked on 3 distressed or unsure seconds of 5.

| Problem | Demo now | Next version | Check before keeping |
|---|---|---|---|
| Mic so loud it clips: a handoff the borrower did not cause | Poor audio is skipped; 10 s of it hands off | **Built:** two clipped seconds in the first 10 show "mic too loud: turn it down" on Talk and Chats. | The warning shows on a loud mic and not on a normal one; the 10 s handoff stays |
| Barge-in level is fixed (RMS 900, browser 0.027), so noise on a sensitive mic could stop Ava | `stopDetector` in `frontend/src/lib/dev/mic.ts`, `Interruption` in `backend/phone/barge.py` | **Built:** a third of the borrower's usual speaking level, between half and three times the old value. | Noise does not stop her; a soft voice still does |
| Very quiet mic: seconds of speech missed | Quiet is judged against the call's noise floor, never below -55 dBFS | Measure on real quiet mics before changing anything | Speech seconds read against what was said |
