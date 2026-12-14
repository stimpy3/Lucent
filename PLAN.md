# Lucent: plan, demo and call scripts

Finals: 15–18 Dec 2026 at IIT Bombay. 20 minutes for presentation and live demo, then 5 minutes of Q&A.
This file holds what is left to do: the day plan (part 1), the demo rules and plan (part 2), the call scripts (part 3) and after-finals items (part 4).
Tick a box by changing `[ ]` to `[x]`.

# Part 1: day plan (5–14 Dec 2026)

**Plan changed 7 Dec:** build everything by **11 Dec**. 12–14 Dec are for the report, slides, rehearsal and fixing what breaks. Cut: commitment credibility, and the "can't pay vs won't pay" mock.

## Day 1 · 5 Dec (done)
- [x] Core: decisions made 5 Dec ([docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)): distress groups, 70/15/15 split, red flags hand off at once, two escalation actions added
- [x] Core: download RAVDESS, CREMA-D and MUSAN (RAVDESS 1,440 clips; CREMA-D 7,442; MUSAN noise only, 930 files)
- [x] Core: accept Svarah terms on Hugging Face (3 files downloaded, about 1.1 GB)
- [x] Core: OMG-Emotion human-scored test audio (3,229 clips, about 5.8 h; 284 of 495 videos still online)

## Day 2 · 6 Dec (done)
- [x] Data: test Indic Parler-TTS for Indian-English same-sentence clips. Result (7 Dec): **dropped**, the team could not tell calm, sad and angry apart (`scripts/tts_matched_pair.py`). Indian English same-sentence stays a stated gap; demo matched pair uses MaSERC
- [x] Data: BhavVani (Hindi) audio downloaded from Drive, audio extracted, labels matched (7,991 clips)
- [x] Decide: resigned state: kept, rule-derived from voice against the borrower's baseline, counts as vulnerability, so immediate handoff (HOW_IT_WORKS.md section 4)
- [x] Core: speaker split, test set locked ([docs/DATASETS.md](docs/DATASETS.md) section 4; all leak checks pass; Basis Hindi added 7 Dec, all 47 speakers to training)
- [x] Core: phone-quality audio (G.711/AMR-NB) and MUSAN noise (`scripts/phone_sim.py`)
- [x] Differentiator: safety latch and fuzz tests (`lucent/latch.py`, `tests/test_latch.py`, `scripts/fuzz_latch.py`: 100,000 calls, 0 rule breaks; 5 planted bugs all caught)

## Day 3 · 7 Dec (done)
- [x] Core: GPU PyTorch installed; phone copies of all speech clips made once (`scripts/make_phone_copies.py`)
- [x] Core: step 3 features: WavLM (87,651 files) + audEERING energy/mood scores (`scripts/extract_features.py`)
- [x] Decide: stressed = rule on energy/mood vs the borrower's own normal (HOW_IT_WORKS.md section 4)
- [x] Core: clip models trained: GRU, LSTM, no memory (~0.78 on phone audio, chance 0.33), 3 seeds each (HOW_IT_WORKS.md section 14)
- [x] Core: simulated calls (`lucent/simcalls.py`) and GRU trained on them (`scripts/train_calls.py`): steadier readings, half the false handoffs, ~1 s faster alerts
- [x] Check: no-memory model trained on calls: barely improved, so the gain comes from memory

## Day 4 · 8 Dec: make the detector usable
- [x] **Core, first job:** cut false handoffs. Done 8 Dec, partly: diagnosis found a timing shortcut (fixed with varied-timing calls, model retrained); latch tuning checked on held-out halves overfits (only 89% distress caught on unseen people), so the current rule stays (127 of 288 false, 97.5% caught on the worse half). Most false handoffs are in the calm opening; 3 people's calm voice reads as distressed → speaker normalisation is the next fix (step 1 below; HOW_IT_WORKS.md section 14). **Replaced 8 Dec evening:** speaker normalisation and 3 other model fixes gave no gain; the 127 assumed every acted sad clip must be caught, which broke (label noise). Now: ~26% false handoffs at ≥ 95% audible-distress recall (HOW_IT_WORKS.md section 14, "Operating point")
- [x] First thing: read last night's results (HOW_IT_WORKS.md section 14: 3-seed averages, sqrt weights, memory check `calls_nomem_init_s42`)
- [x] Core: simple baseline (eGeMAPS + logistic regression): 0.55 vs our 0.78 on phone audio (why: HOW_IT_WORKS.md section 10, "Baselines")
- [x] Training and validation report: `docs/report/Lucent_training_report.pdf` (rebuilt by `scripts/make_report.py`; plain captions, held-out latch result)
- [x] Quick checks on false handoffs: not caused by clip joins; Hindi calm read as distressed most (27–29% of seconds); flat loudness is the steadiest link; a baseline on the model's output only gives 127 → 111 (HOW_IT_WORKS.md section 14)

**Rest of today, in priority order (set 8 Dec evening):**
1. [x] Tested 8 Dec: **no gain** (139 vs 127 false; 129 vs 127 at ≥ 95% caught; Hindi worse). v1 stays (HOW_IT_WORKS.md section 14). Next in the same line: weight each person equally, then softer class weights. Original task: **Core, top priority: speaker normalisation** (the brief: "normalise speakers without turning the model into a demographic proxy"). Adjust each voice's features to that person's normal *before* the model hears it, then retrain and re-run the false-handoff count and the held-out latch check. Must also pass the **"starts distressed"** test (a borrower distressed from the first word must still be handed off), and must not hurt the gender/language fairness numbers
2. [ ] Explainability: moved to Part 2, "Explaining each alert" (demo work, after the detector). Discuss before building
- [x] Also tested 8 Dec evening (HOW_IT_WORKS.md section 14): equal weight per person (no gain); label noise (56% of CREMA-D "distressed" clips sound calm to listeners); natural speech read as distressed 3× more than acted calm; training without the noisy clips. **Decided: target ~10% false handoffs (12.5% max); safety is counted on distress people can hear** (HOW_IT_WORKS.md section 6). On that count, v1 with its distressed lean turned down looked like ~15% false, but on 1,152 fresh calls it is **~26% at the 95% bar** (not confirmed; a few people decide every number).
- [x] **Model training paused (decided 8 Dec night):** v1 (`calls_gru_varied_s42`) at distressed scaling factor m ≈ 0.28 is the working model. No more training until the pipeline runs. The test set stays locked: no test numbers until the model and m are frozen, and then it is run once (the team picks the day; PLAN says 11 Dec).
3. [x] Decide the handoff rule (for now: m ≈ 0.28, current latch 2 of 3), now with the audible-distress count: distressed scaling factor m ≈ 0.28 gives ~26% false at ≥ 95% audible distress caught (fresh calls). Still far from 10%: needs model fixes (natural calm speech) and more validation people
4. [ ] Core: stressed and resigned rules
5. [ ] Core: first full run: audio in, action out
6. [ ] Differentiator: crying and sigh tags (first to move to Day 5 if behind)

## Pipeline handoff brief (8 Dec night): for whoever builds the pipeline

**The basic idea in one line:** borrower's voice in → every second, the model says how they sound → a fixed safety rule (the latch) picks the bot's next action → once distress is detected, only "hand off to a human" is possible until the call ends.

```
audio (file or mic, 16 kHz) → every 1 s: WavLM on the last 3 s → GRU (memory of the call)
  → P(calm, angry, distressed) + arousal/valence → × m on distressed → reading
  → rules on top (stressed, resigned, red flags) → CallGuard (lucent/latch.py) → action + UI
```

**Ground rules (do not break):**
- **The model is done for now. Don't retrain it, don't touch its files, don't change m (0.28) or the latch numbers.** Use it as a black box: `lucent/pipeline.py` → `Detector` loads it. Ask Sohan before any change to the model side.
- **Never open the test set.** No script that reads `split == "test"`, no test people's audio. Try things on validation practice calls (`scripts/run_live_calls.py`) or your own recordings.
- Every action goes through `CallGuard.step` in `lucent/latch.py`. Never pick or show an action any other way. Don't edit the latch rules; `scripts/fuzz_latch.py` must still pass.
- Never commit data or model weights. Never play BhavVani, OMG-Emotion, Nonspeech7k or EmoTa audio (Part 2 rules below).
- Log what you build and decide in docs/HOW_IT_WORKS.md (section 3 for the pipeline, section 14 for measurements). No new doc files.

**What already works (8 Dec):**
- `lucent/latch.py`: the safety latch, fuzz-tested (0 rule breaks).
- `lucent/pipeline.py`: `Detector` (WavLM + GRU, loaded once) and `Call` (feed audio chunks → one record per second: probabilities, reading, action, latched, ms). First version.
- `scripts/run_live_calls.py`: runs validation practice calls as audio through it and checks it against the offline numbers.
- Speed: WavLM on a 3 s window takes ~340 ms on the laptop CPU; the 500 ms budget fits.

**Features to build, in order** (brief = required by the problem statement):

| # | Feature | Why | Notes |
|---|---|---|---|
| 1 | Audio file input + live microphone input | Brief minimum | 16 kHz mono; the mic via e.g. `sounddevice`, feeding `Call.feed` |
| 2 | Arousal/valence track, −1 to +1, every second | Brief minimum | The model's second head (`model.av`) gives 0–1: show 2x − 1. `gru_step` must return it too |
| 3 | A discrete state per turn | Brief minimum ("per turn") | Group seconds into speaking turns (split on silence); one state per turn |
| 4 | Decision layer: action every second, distress alert, handoff trigger | Brief minimum | Already inside `CallGuard`; show alert + reason |
| 5 | Latency per update logged and shown | Brief metric (< 500 ms on CPU) | `Call` already returns `ms`; report median and 95th percentile on CPU |
| 6 | Demo screen: live affect track, state, alert, action; escalation buttons greyed out after the latch | Brief demo requirement | Plain is fine; polish last |
| 7 | Matched-text pair in the demo (same words, two emotions) | Brief demo requirement | Sohan's "haan ji" recordings or MaSERC/SUBESCO (Part 2 rules) |
| 8 | Ethics note: how distress → handoff is enforced in code | Brief demo requirement | Point to `CallGuard` + fuzz tests |
| 9 | Stressed rule | Our 5 states | Arousal above the caller's own start, mood neutral or negative, not angry/distressed (docs/HOW_IT_WORKS.md section 4) |
| 10 | Resigned rule (latches like distress) | Our 5 states; catches quiet giving-up | Quieter, flatter, slower than the caller's own first 6 s of speech, for ~10 s (section 4) |
| 11 | Red flags: no reply to a direct question, sudden calm after anger | Our design | Close the latch at once (section 6) |
| 12 | Better silence detection | Robustness | Now a simple loudness check (−45 dBFS); a proper voice-activity detector if needed |
| 13 | A simple scripted bot for Mode A | Demo | The bot *requests* actions; the latch decides |
| — | Extras, only after 1–13 (cut order below) | | Feedback loop, collector tone monitor (brief stretch goal), "haan ji" detection, Mode B handoff screen + tip card, crying/sigh tags |
| ✓ | Commitment-credibility score | Built 13 Dec (was cut 7 Dec) | Points checklist, not tested on outcomes |

**Checked 8 Dec:** live features match the training features (correlation 0.96 per clip), the GRU stepping matches offline exactly, and per-clip readings agree (0.71). An earlier "0.09" was a flawed comparison (single seconds drift apart over a call). Full 288-call live vs offline handoff check: running (result in docs/HOW_IT_WORKS.md section 14). Live calm clips read a little more distressed than offline (0.13 vs 0.09 on average).

### Live mic test, 8–9 Dec night (details: HOW_IT_WORKS.md section 14)
- v1 handed a calm person off at 7 s on the laptop mic (61 of 63 s read distressed). Cause: acted-only training data (room echo is part of it).
- Trial engine **emotion2vec+ large** added behind a switch: `python -I scripts/lucent_demo.py --mic --cpu --engine e2v-large --m 0.013`. Fresh practice calls: 14.9% false handoffs vs 32.6% for v1 live. Read Sohan's minute as neutral ~55 of 63 s.
- Live test 9 Dec 00:52 (Sohan): calm read calm, acted angry read angry, acted scared read distressed (handoff at 40 s, when he switched). One person.
- Speed in the live demo on CPU: 669 ms median, over 500. Fix options: GPU (46 ms), the base model, or updates every 1.5 s.
- To do before choosing it: 2–3 more people on the laptop mic; Hindi calm (24/24 handed off); confirm the licence with the organisers; decide whether v1 or emotion2vec+ goes into the demo.
- 9 Dec, branch `e2v-features-gru`: our GRU trained on emotion2vec+ features (`--engine e2v-gru`). Validation is better than v1 (clip UAR 0.805 vs 0.781; call 0.886 vs 0.830). On fresh calls, the honest rule picks m = 2.0, giving 30.9% false handoffs, no better than emotion2vec+ as downloaded (14.9%). Cause: Hindi distress reads calm. At m = 0.4 it is 12.5% false, but that m was picked on the test calls. Hindi calm is now mostly fine (1/12). Next: a third fresh call set to settle m; Sohan tries it on the mic.
- 9 Dec 09:34, seed 2 (third fresh set, scoring fixed in advance): ours at m = 0.4 gives **11.5% false handoffs, 97.9% caught: passes** (target ≤ 12.5%). emotion2vec+ as downloaded: 14.9%. v1: 33.0%. Demo command: `--engine e2v-gru --m 0.4`. Next: Sohan + 2–3 people on the mic, and speed on CPU.

## Day 5 · 9 Dec: decision layer and safety
- [ ] Core: all paths feed the latch; actions (continue, slow down and empathise, offer restructuring, hand off). **9 Dec: action ladder built** (`lucent/policy.py`, HOW_IT_WORKS.md section 5); left: resigned and the vocal tags feeding the latch, once tuned
- [ ] Differentiator: collector tone monitor
- [ ] Differentiator: "haan ji" detection (call scripts in part 3 reviewed)
- [x] Differentiator: simple live dashboard (mic demo, engine switch; brief's 5 states panel added 9 Dec)
- [x] Engine choice: **keep `calls_e2v_s42` with memory, m = 0.4** (9 Dec). No memory doubles long-anger false handoffs (45% vs 23%); the long-anger retrain is no better (23%). Open: long anger still 23% false (HOW_IT_WORKS.md section 14)
- [ ] Stressed and resigned rules (`lucent/brief_states.py`, live on the dashboard, display only): set thresholds so they rarely fire on calm practice calls; check resigned on the calm-sounding distress calls; stressed switches the bot to "slow down" (resigned never hands off, decided 12 Dec)
- [ ] Vocal event tags (decided 9 Dec: strong tags only, no weak cues):

  | Tag | Effect |
  |---|---|
  | Crying / sobbing | distressed, red flag: hand off after **2 windows** (1 window once its false alarms on speech are measured) |
  | Sigh | switches state: low energy → resigned, high energy → stressed |
  | Screaming / shouting | angry or distressed; the model's reading decides which |
  | Cough, sneeze, throat clearing | those seconds are skipped (not scored), like silence |
  | Laughter, sniffing, breathing, yawn | not tracked |

  Steps, in order:
  1. [x] Tagger picked and downloaded 9 Dec: **EfficientAT mn10_as** (`mn10_as_mAP_471.pt`, 19.7 MB, MIT licence, GitHub releases v0.0.1; code commit a425fdc) in `models/efficientat_mn10/` (git-ignored). Chosen over PANNs Cnn14_16k (359 MB, CC BY 4.0) for size and CPU speed. All labels present in its 527 AudioSet classes: Crying, sobbing (22), Whimper (24), Wail, moan (25), Sigh (26), Screaming (14), Shout (8), Yell (11), Cough (47), Throat clearing (48), Sneeze (49). Expects 32 kHz audio (ours is 16 kHz: resample).
  2. [x] Measured 9 Dec (HOW_IT_WORKS section 14): coughs and throat clears are fine; **sneezes (21%), sniffs (42%) and sighs (24%) of calls get an angry/distressed reading** vs 4% for calm speech. Skip rule needed for sneeze and sniff.
  3. [~] 9 Dec, validation: crying 96% caught at ≤ 1% calm-speech false alarms (AUC 0.96), bar passed; cut-offs not set in the pipeline yet (tiny, may be fragile). Thresholds on the validation parts of Nonspeech7k (crying, screaming) and VocalSound (sigh, cough, sneeze, throat clearing); test once on their test parts.
  4. False alarms on ordinary speech: crying, sigh and scream tags on calm practice calls; speaking seconds wrongly skipped by the cough filter.
  5. Kept apart from the emotion model (no retraining); tags only add caution, never lower a state. Show tags on the dashboard ("crying at 42 s").
  - Never play Nonspeech7k clips (licence).

## Handover, 9 Dec evening: model work stops here; the team takes the next part
**What works now** (all on branch `e2v-features-gru`; details in HOW_IT_WORKS.md):
- Engine: our GRU on emotion2vec+ large features, `models/calls_e2v_s42`, m = 0.4 (pass `--m 0.4`: the pipeline default is still 0.28). Reads calm / angry / distressed every second.
- Safety latch (`lucent/latch.py`): fuzz test 100,000 calls, all 5 rules held; 15 unit tests pass (9 Dec).
- Action ladder (`lucent/policy.py`): slow down, then offer restructuring; blocks pushing for payment for 60 s after tension. Never hands off itself.
- Stressed / resigned (`lucent/brief_states.py`): rules against the borrower's own first 6 s of speech (2 closest of three 2 s parts). Display only, thresholds not tuned.
- Sound tagger (`lucent/tagger.py`, `--tags`): shows crying, sigh, sneeze, etc. Display only.
- Dashboard: `scripts/lucent_demo.py` (README 3b).

**Built but switched off (needs a test before turning on):**
- Crying red flag: `CRY_CUT = None` in `lucent/pipeline.py`. Set it from false alarms on **phone-quality** practice calls (`python -I scripts/run_live_calls.py --engine e2v-gru --tags --phone --n 96`, then rescore at m = 0.4), then check crying is still caught on phone-quality Nonspeech7k val clips. Validation on clean audio: crying 96% caught at ≤ 1% calm-speech false alarms.
- Skip sneezes and sniffs like silence: `SKIP_SOUNDS` in `lucent/pipeline.py` (crying is never skipped). Needed: our model reads sneezes (21%) and sniffs (42%) as angry vs 4% for speech. Set the cut-offs so ≤ 2% of real speaking seconds get skipped on phone-quality practice calls, then rerun `scripts/check_nonspeech.py --part B` on fresh clips.

**Known problems, not fixed:**
- Laptop CPU: 702 ms per update (+95 ms with the tagger); the brief wants < 500 ms. First thing to try: int8 compression of emotion2vec+ (no retraining), check the readings still match.
- Long anger (60–120 s) still hands off wrongly in 23% of calls: the model drifts from angry to distressed. Decided 6 Dec: anger that keeps going after the bot tried to calm things should hand off on purpose, with its own reason ("angry for X s after offering restructuring", X chosen before testing). Not built.
- `models/calls_e2v_s42` uploaded 9 Dec to the private Hugging Face repo `lucent-rebased/calls_e2v_s42` (download check: identical file). README 3b has the download line.

**Not started:** text-only comparison model (branch `text-only-baseline`, empty), matched-text demo pair (MaSERC/SUBESCO), ethics note, collector tone monitor, "haan ji" detection, locked test (11 Dec), report, video.

## Day 6 · 10 Dec: agentic loop and recordings
- [ ] Differentiator (agentic): **feedback loop**. After an action (e.g. "slow down and empathise"), check whether the borrower's stress dropped over the next ~20 s; if not, move to the next step (offer restructuring, then hand off). The loop can never pick an escalation action once latched.
- [ ] Demo audio: Sohan records the "haan ji" matched pair on a phone (demo only, never training or accuracy claims): "Haan ji... theek hai. Ho jayega." / "Yes... okay. It will be done." / "हो... ठीक आहे. होईल." each said normal, given up (long pause, slow, quiet, flat) and angry. Files in `Downloads\Lucent_my_voice`, named like `hindi_1_normal`
- [ ] Differentiator: matched-text pair in the demo
- [ ] Core: comparisons on validation (noise training, baseline, each path)
- [ ] Overnight (branch `e2v-pca-simple`): final model comparison, GRU vs LSTM vs PCA vs logistic regression on practice calls. Start: `powershell -ExecutionPolicy Bypass -File scripts\final_compare.ps1` (~2.5 h, estimate; nothing else on the GPU). Morning: `python -I scripts/final_table.py` gives the table for the PPT. Plan and pass rule: HOW_IT_WORKS.md section 14, 10 Dec.

**Done on `dev/soumil`, 10 Dec** (details: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) sections 6, 14, 15; task list: [docs/PLAN.md](docs/PLAN.md)):
- [x] Pipeline behind a backend API, call desk, Dev and Talk screens, Docker files, results-table script
- [x] Rules changed: lock only on distress, unsure, crying or 10 s of poor audio; resigned, sudden calm and silence shown, not locked
- [x] Crying is in the final version (13 Dec): the crying add-on hands off
- [x] Decide whether resigned, sudden calm and silence lock: decided 12 Dec, none do; silence has no effect at all
- [ ] Test the 10 s poor-audio limit
- [ ] Re-measure false handoffs (the 11.5% was measured on 9 Dec, before these changes, not re-tested yet)
- [ ] Rehearse takes F (sudden calm) and G (no response): they now show a note and block pressure, they do not hand off

## Day 7 · 11 Dec: locked test and freeze
- [ ] Core: locked test run once: Svarah false alarms, OMG-Emotion human agreement, Rasa Tamil unseen language, noise, gender, age, leakage, speed; **freeze model**

### Test-day rules (drafted 9 Dec; finish and sign off before any test file is opened)
Why: the 11.5% on practice calls (seed 2) is optimistic, because m = 0.4 was picked on seed 1, and 82% of seed 2's clips are also in seed 1 (same 24 validation people). The locked test is the first clean number. These rules make sure a bad result there is still usable.

**Before 11 Dec (no test files touched):**
- [ ] 3–5 new people (in no dataset) on the laptop mic: one calm call and one distressed call each, `--engine e2v-gru --m 0.4`. Fixes allowed, since this is not the test set.
- [ ] Each test area run on **validation** first: noise, gender, age, Hindi, speed. Problems found here can still be fixed.
- [ ] Known limits written down now, so they are not surprises: CPU 702 ms (target 500), Hindi calm unstable between call sets, long anger 23% false handoffs.
- [x] Crying (decided 10 Dec: the one weak spot fixed now; the rest stay as limits). 11 Dec: crying add-on (small neural net, strict cut) hands off (branch `tagger-crying`; HOW_IT_WORKS.md section 14, "10 Dec, night"). Write it in "Frozen" below.
- [ ] Report must say plainly (so judges don't find it first): Hindi calm speech is often read as distressed (27–29% of seconds); quiet, flat sadness is not caught (we catch audible distress); untested on TV/radio crying in the background.

**Frozen (write the exact values in before running):**
- Model folder: `models/calls_e2v_s42` (SHA-256 of all its files joined in name order: `0a30054c67a7d6256d3ef8a57d869b312694cf60f6ed7ad6f36897339c722440`)
- Engine and m: `--engine e2v-gru`, m = 0.4 (set in `lucent/pipeline.py`, `E2V_GRU_M`); phone-line filter **off** for the trial (`--live-filter off`), decision for the final still open
- Commit: the one that holds this line (`git log -1 -- PLAN.md`); exact commands: `python -I scripts/run_live_calls.py --engine e2v-gru --tags --cry --live-filter off --split test --part N --final` and `python -I scripts/evaluate.py --engine e2v-gru --split test --part N --final`, N = 1 (trial), then 2, 3, 4

**Pass bars (fixed before running; numbers marked ____ to be agreed by the team):**
| Check | Bar |
|---|---|
| Practice calls built from test people: false handoffs | ≤ 15% (was 12.5%; set 11 Dec from validation, 12.5% with a range of 6.6-19.1%, before any test run) |
| Same: audible distress caught | ≥ 90% (was 95%; set 11 Dec from validation, 93.4% with a range of 84-100%, before any test run) |
| Svarah (calm Indian English): calls handed off | ____ |
| Rasa Tamil / EmoTa (unseen language) | ____ (report only, or a bar) |
| Speed, laptop CPU, median | < 500 ms (expected to fail: known) |
| Gender / age gap in false handoffs | ____ |

**Test in quarters 1-4 (main acted test people only), part 5 whole (decided 11 Dec, replaces halves A and B):**
- **Separate crying score (decided 11 Dec):** run once, beside the emotion score, never mixed into it. Report two numbers: adult crying caught, and baby crying or calm talk handed off by mistake. Pass bars: caught ≥ ____, wrong handoffs ≤ ____ (fill before running).
  - Test crying: 205 Nonspeech7k test clips from 38 recordings; by file-name IDs none of those recordings is in train or val. Never play them in the demo.
  - [x] Mark each clip adult or child by ear, without seeing any model output (`data/listen_crying_test/mark.html`, git-ignored; F adult, K child, U unsure, N not crying). U and N are left out of the score. Done: 80 F, 99 K, 26 U (`labels.csv`).
  - [ ] Build the crying test calls (as for the validation crying calls, with test speakers and test crying) and their scoring script; check it on validation first.
- Done 12 Dec, before opening anything (replaces the 11 Dec split, never used): the 51 test people who can make practice calls, and everyone else, were dealt to quarters 1-4 by `backend/scripts/make_test_parts.py` (seed 20261212; uses only IDs, genders and clip counts). EmoTa and Rasa Tamil are spread over all quarters, so every quarter has every language that has enough people. File `data/test_parts.csv` (git-ignored), SHA-256 `93fcf37fee695d73608f1aa948dedff1030b0a7483d4c81aebc68b76c7fe512b`. Svarah, MUSAN and Nonspeech7k are not made of people: they run whole, once, at the end.
- Calls: test calls are built from the audio files (`backend/lucent/testcalls.py`; the test set has no saved features), 12 per person, same recipe as validation: varied timing (opening 5-60 s), 5 storylines with the first one shifted per person, one clip never twice in a row. Balance report per quarter: `python -I scripts/check_test_calls.py`.
- **Quarter 1 is a trial. It does not count.** Calls: 156 from 13 people (Bengali 1, English 4, Hindi 2, Tamil 6; 6 women, 7 men). Same mix as the full test on storylines (19-22% each), gender (46% women vs 49%), call length (median 74 s vs 76 s) and when distress starts (first distress at 12-82 s, overlapping across storylines). Does not match: Hindi is 15% of its calls (8% in the full test; Hindi people exist only in quarters 1 and 2), Marathi has no call person in quarter 1 (only one in the whole test, in quarter 3; MaSERC is scored on clips). Tamil, the unseen language, is 46% of all calls: the headline bars are therefore judged on the **seen-language calls only** (English, Bengali, Hindi, Marathi), and Tamil is reported on its own, with no bar.
- What quarter 1 runs (each exactly as the full test will):
  - Practice calls, whole pipeline: `python -I scripts/run_live_calls.py --engine e2v-gru --tags --cry --split test --part 1 --final`. Gives false handoffs and distress caught (bars above), split by language and gender.
  - Single clips: `python scripts/evaluate.py --engine e2v-gru --split test --part 1 --final`. Gives UAR, distress recall at 5% false alarm, gender and noise splits.
  - Not in quarter 1 (not made of people, or not built yet): Svarah, OMG-Emotion, Indian English, MUSAN noise, speed on laptop CPU, the separate crying score. These run once, at the end.
- **Quarter 1 result (12 Dec, trial, filter off):** with BhavVani 156 calls, 35.3% wrong handoffs, 57 of 67 distress caught; seen languages 22.6%. **BhavVani dropped from the test (decided 12 Dec after seeing quarter 1; reason: bad labels, see DATASETS.md section 9).** Without it: 144 calls, 31.9% wrong handoffs, 56 of 66 caught; seen languages 72 calls, 13.9% (10 calls), 37 of 38 caught. Tamil (unseen) still about 50%. Both versions go in the report. Quarters 2-4 run without BhavVani (`EXCLUDED_FROM_TEST` in `lucent/testcalls.py`); the split file and its hash are unchanged.
- Other quarter 1 findings: the crying add-on handed off 9 calls from two voices (`b4`, EmoTa `e16`), in every state, so it reacts to the voice, cause unknown, cry settings left alone; Tamil errors go both ways by person; single-clip UAR 0.414 (chance 0.333), dominated by two people.
- **Quarters 2-4 result (12 Dec, once):** seen languages 21.1% wrong handoffs (bar ≤ 15%: **missed**), 96.5% distress caught (bar ≥ 90%: met); Tamil 44.9% and 55.3% (report only). Full numbers: HOW_IT_WORKS.md section 14.
- If quarter 1 shows nothing broken: run quarters 2, 3 and 4 once each. The final result is quarters 2-4 plus the whole sets. Quarter 1 is shown as the trial.
- If quarter 1 shows a bug: fix it, say so in the report, and the final result is still quarters 2-4.
- Judge quarter 1 only for "is anything broken or absurd": with 6-7 people in the seen languages its range is wide (see `scripts/bootstrap_ci.py`).

**After seeing results, allowed:** report them, explain causes (with tests), add demo safeguards, write down limits.
**Not allowed:** change the model or m and then call the test number the result. Re-running a quarter. Picking which quarters to report.
**If something fails:** the frozen result stays the headline. Any fix is reported separately as "fixed after seeing test quarter 1, checked on quarters 2-4".
- [ ] Differentiator (Mode B): **handoff screen** + **tip card** (fixed lookup, no LLM: stressed → IDEA questions, offer an extension; distressed or resigned → TEXAS, no payment ask; angry → listen first. Sources in [docs/JUDGE_QA.md](docs/JUDGE_QA.md))
- [ ] Differentiator (Mode B, if time): stairway step indicator; RBI checks (calls outside 8 a.m.–7 p.m., aggressive collector tone)
- [ ] Differentiator (agentic, if time): post-call summary (small local open-source model, never changes the latch or actions)

## Buffer · 12–14 Dec
- [ ] 12 Dec: report and slides; fix failures (model stays frozen)
- [ ] 13 Dec: polish the demo; backup video
- [ ] 14 Dec: rehearsal

## Cut order if behind
1. Post-call summary (not in the brief)
2. Mode B extras (stairway indicator, RBI checks, then tip card and handoff screen)
3. Crying and sigh tags
4. Live dashboard polish (keep a plain version)

Cut 7 Dec: commitment credibility prototype; "can't pay vs won't pay" mock; adversarial head; recording Hindi tired/distracted calls.

Two modes (decided 6 Dec): **Mode A**: the bot talks first; Lucent picks its actions and hands off on distress (brief's must-haves; resigned no longer hands off, decided 12 Dec). **Mode B**: after handoff, Lucent helps the human agent with live state and tips (extra, built after the detector works). Not doing: LLM-written suggestions; claims that it raises repayment (needs a lender pilot).

Always keep: the safety latch, "haan ji" detection, the collector tone monitor and the feedback loop.

What the brief requires vs extras (6 Dec): the brief's minimum is a detector plus a decision layer (continue, slow down and empathise, offer restructuring, hand off), a distress handoff locked in code, and the evaluation. The feedback loop and post-call summary are our agentic extras, built after the core.
Never cut the Hindi + Indian English matched-text recordings: the brief makes them a core requirement, not a stretch goal.

## Open items

### Still left, required by the brief (listed 12 Dec)
- [ ] Matched-text pair in the live demo (the "haan ji" recording would do)
- [ ] Content-invariance test against a text-only model
- [ ] Arousal/valence accuracy (CCC) on held-out data
- [ ] Fairness by gender, age and region (gender partly done, HOW_IT_WORKS.md section 14; age not measured)
- [ ] Latency under 500 ms per update on a laptop CPU (our model: 702 ms, 9 Dec)
- [ ] Technical report, 6 pages at most
- [ ] Results summary table, one row per metric ("not attempted" where skipped)
- [ ] README: how to reproduce every reported number
- [ ] Backup demo video, 3 minutes at most
- [ ] Slides and rehearsal

### Other open items
- [x] **Call end, report and last date (built 13 Dec, not tried with real speech):** (1) Ava ends the call once the checklist is complete: the borrower has agreed to pay on a date. (2) A short report: what was said and the agreed date. (3) A users DB per customer, with the **latest repayment date** the lender allows. (4) When the borrower keeps pushing the date out, Ava says that is the latest date she can offer. Rules to keep: only the lender's stored date (the model never invents one), said only while the latch is open and the voice reads calm, never for a vulnerable customer, no threat or urgency words. Decided 13 Dec: refusing the latest date hands off to a person. A distressed voice hands off at once (as now); a vulnerable customer gets a gentle line with no date or amount.
- [ ] **Resigned on payment replies (13 Dec, not built):** check it once per reply to a payment question (voice only, at least 3 speaking seconds); add a second reason from the conversation when they agree only after 3 dodges.
- [ ] **Try branch `langgraph-flow` by voice (first thing 14 Dec):** its folder has no voice model or `.env`, so bring it into the main folder first.
- [x] **Commitment-credibility score (built 13 Dec, not tried on a real call):** a points checklist from the voice only, in the call report and ticket (`lucent/credibility.py`). Words-only comparison dropped: no payment results. Points chosen by us and not validated.
- [ ] **Agreed on 13 Dec, not built:** confirm who answered before any amount; hand a vulnerable borrower off with no question; fixed offers (earlier date, latest date, late fee only if asked); call outcomes and follow-up list in the database.
- **Decided 13 Dec, building on `langgraph-flow`** (compared with `origin/demo/soumil`, which stays untouched):
  1. Hindi and English through Sarvam. A language model reads replies; no word lists. Rules pick Ava's line; tone and pace follow how they sound and who they are.
  2. "Stop" or "give me a person" hands off at once.
  3. Three replies with no progress: one last question (amount and latest date). Yes is noted; anything else ends the call politely, saved as "Not agreed", still open. If they do not sound calm, no last question. No handoff and no callback for dodging.
  4. A date is read back and needs a yes before it is noted. Every saved call leaves a ticket.
  5. Latest date: 10 days from the call, 5 for someone who has broken 2 promises (his borrower profiles).
  6. The opening says it is an AI, is recorded and analysed, and that "stop" ends it.
  7. Handoff pop-up: the call report with "Take the call" and "Send to" a colleague (simulated), no timer. Other endings keep the 15 s report.
  8. No vulnerable, senior or HNI labels (changed later on 13 Dec): a call that shows distress hands off, and **while a ticket needs a person Ava does not call that borrower**. A callback only if they ask for one.
  Kept unchanged: refusing the latest date hands off to a person.
- [ ] **What to store after a call (13 Dec, open).** Check against the database design on `origin/demo/soumil` (`backend/db/schema.sql`, `borrower.sql`; tables `call`, `call_second`, `transcript_line`, `ticket`, `ticket_event`, `borrower`). Tick each once the team has decided. This branch saves nothing yet. Audio is never saved (both agree).
  - [ ] Outcome of the call (agreed, handed to a person, not completed)
  - [ ] Why it went to a person, including words ("asked to stop"): the schema has only `latch_reason`
  - [ ] Agreed date (`ticket.close_by` may cover it)
  - [ ] Voice state: each second (`call_second`, in the schema) or only at each reply?
  - [ ] Flags: evasive count and reasons, no-progress count, words say yes but voice does not: not in the schema
  - [ ] Time of the call and model version (`call`, in the schema)
  - [ ] Transcript: the schema saves every line (`transcript_line`). Keep it? For how long, and who can read it?
  - [ ] Health or personal reasons the borrower mentions: suggested not to save; check `ticket.words` and `borrower.notes`
  - [ ] Does the opening consent line cover whatever is kept? How is it deleted if they ask?
  - [x] **Saving built and tested with stand-ins (13 Dec):** lines, readings, one ticket per call with its report, in Postgres (`docker compose up -d db`). Not tried on a live call. Start Docker before the backend, or nothing is saved
  - [ ] Per borrower: `evasive` as a field (did they dodge the payment question)
  - [ ] Per borrower: is the case still open (a call that made no progress leaves it open)
  - [ ] Per borrower: how many calls so far
  - [ ] Per borrower: how many delays (times the payment was put off)
  - [ ] Later, after the above: the main dashboard shows who to deal with first (a priority list). How it is ranked is not decided
- [ ] **Answer delay (optional extra, decided 12 Dec, not built):** in the after-call analysis, show the caller's average delay before answering, and the question that took longest, with its delay. Count from when Ava finishes the question to the caller's first speech. Display only: no "evasive" label, no effect on pressure or handoff. Store it or show it as a metric.
- [ ] **Bot demo (later, not built yet):** a voice bot that talks to the borrower, so Mode A can be shown live. When building it: keep the bot's voice and the borrower's voice on **separate channels**, and feed Lucent only the borrower's. Today the demo averages a stereo file into one channel (`scripts/phone_sim.py`, `_load`), which would mix the bot into the borrower; add a channel choice then (added 10 Dec).
- Architecture diagram doesn't yet show: crying/sigh audio tagger, low-confidence → human handoff. (Adversarial head was cut; remove it if drawn.)
- Finals rules still unknown: demo format, time limit details, internet access.
- Ask in the Techfest Doubt section if unsure about research-only dataset licences.

### From Soumil's PR review (10 Dec, PR #1 `dev/soumil` → `main`, not merged)
Undecided (decide on the next team call):
- [x] **Resigned:** decided 12 Dec: **never hands off**. It is shown only and changes no action (stressed too). Reason: the brief only requires this for distress or vulnerability, and our resigned rule is an untested hint, not a detection. (Replaces the 6 Dec decision that it latches like distress.)
- [x] **Sudden calm after anger:** decided 12 Dec: blocks pressure only, never locks.
- [ ] **Bad audio** (PR detects clipping and dropouts; the latch counts it as unsure, so 2 bad seconds out of 3 hand off). Leaning: skip short bad patches like silence, block pressure while audio is bad, hand off only after a long bad stretch (~10 s, untested).
- [x] **Silence after a question:** decided 12 Dec: no lock and no effect on pressure. It is only recorded, for the answer-delay feature.

Being tested (Sohan):
- [x] **Crying red flag (13 Dec):** in the final version through the crying add-on. No further testing planned; not checked on phone-quality audio or real calls. The plain tagger cut `CRY_CUT` stays `None`.
- [ ] **Phone filter on live audio** (PR passes mic/file audio through `phone_line` before the model): does it help or hurt? Hypothesis, not measured: it may hurt the downloaded emotion2vec+ engine, which was not trained on phone audio.

To do:
- [x] PR docs: Soumil restores the 4 docs, CLAUDE.md, Lucent_Abstract.md and the report figures, and adds his changes into them (commits `a082a02`, `f7f6b1c`).
- [x] Test that `frontend/src/lib/guard.ts` (TypeScript rewrite of the latch for scripted desk calls) and `latch.py` decide the same on the same readings, including random sequences (`backend/tests/test_latch_sync.py`; 89 backend tests passed 12 Dec).
- [ ] Mark 11.5% false handoffs everywhere as "9 Dec, before the 10 Dec rule changes, not re-tested". Re-measure once the rules above are settled, on validation only.
- [ ] Push unpushed local work: `e2v-pca-simple` (PCA baseline, overnight comparison) and the crying work on `tagger-crying`.
- [x] JUDGE_QA wording, after Soumil's 10 Dec fixes ("How do you prove no pressure after distress?"; we fix it ourselves): (1) the first sentence still says "once distressed or resigned, only handoff is allowed": drop "or resigned", since only distressed locks now; (2) the 10 Dec note says "it can reopen after 3 calm readings": reword to "pressure is allowed again after 3 calm readings", because the lock itself never reopens. Done 12 Dec.

## Merging the demo branch into main (14 Dec): what must stay

**Never run a plain merge of `demo/soumil` into `main`.** The demo branch deleted about 180 files that `main` has, and those deletions apply with no conflict warning.

| Keep | Why |
|---|---|
| `backend/scripts/` | how the model was trained and tested |
| `backend/results/` | proof for the numbers in the report and for judges |
| `backend/lucent/metrics.py`, `backend/lucent/simcalls.py` | the testing code |
| `PLAN.md`, `Lucent_Abstract.md`, `docs/` (`DATA`, `FEATURES`, `SPEC`, `QA`) | deleted on the demo side |
| the tests, including `test_latch_sync.py`, and `frontend/src/lib/guard.ts` | they protect the safety latch |

The old screens in `frontend/`, the `Dockerfile` and `backend/api/live.py` would go too: drop them only if the team no longer wants them.

Order:
1. Merge `langgraph-flow` (PR 2) into `main` first.
2. When the demo work is ready, bring across only its server and screen code, and check the list of deleted files before committing.

Anything deleted by mistake can be recovered from git history. Datasets and model weights are not in git.

## Research habits
- Tune on validation data only; use the test set late.
- Log every run (settings, random seed, result) in HOW_IT_WORKS.md section 14.
- Repeat key results with three seeds.
- Report missed targets.

# Part 2: demo rules and plan

Read this before building, recording or presenting any demo, demo video or slides.

## Rules: what may be played or shown

- **Never play BhavVani clips** in the live demo, demo video, slides or any recording.
  - Why: BhavVani's licence (signed 5 Dec 2026) says speakers' identities must be protected, the data may not be given to third parties, and use is non-commercial research only. Playing a clip to judges, Perfios or an audience exposes a real person's voice and shares part of the data.
  - Use BhavVani only inside training and testing. Report its numbers, never its audio.
- **Never play OMG-Emotion clips** in the demo or video.
  - Why: the audio was cut from other people's YouTube videos. It is for private research testing only and is not ours to broadcast.
- **Never play Nonspeech7k clips** (crying/screaming). Why: non-commercial licence, and the clips come from other people's freesound and YouTube uploads.
- **Never play EmoTa clips** (Tamil). Why: its licence (signed 6 Dec 2026) forbids redistributing or publicly sharing the data. Report its numbers only.
- **Never put any dataset audio, or model weights trained on it, on GitHub.** The `data/` folder is git-ignored; keep it that way.
- **The team does not record datasets** (decided 6 Dec). Exception (7 Dec): Sohan records the "haan ji" matched pair in Hindi, English and Marathi for the **demo only** (Day 6 above). One speaker, acted: never used for training or accuracy claims. Other audio people hear comes from:
  - **MaSERC (Marathi), SUBESCO (Bengali), Indian Emotional Speech Corpus (Indian English)**: CC BY 4.0, so they may be played. Show the dataset name and authors on screen while playing.
  - The **matched-text pair** for the brief: MaSERC's "तू खरंच असं केलंस" in two emotions, or a SUBESCO sentence.
  - **Basis Global Emotions (Hindi)**: may be played as short excerpts only: each clip ≤30 s, ≤5 min in total per presentation or video, credit "Basis Global Emotions (Basis AI)" on screen, never say or show anything that identifies the speaker. Good for a Hindi matched pair: one speaker reads the same line neutral, then sad.
  - Synthetic voices: tried 7 Dec (Indic Parler-TTS) and **dropped**; emotions were not distinguishable. Do not use them for the matched pair.
- **RAVDESS, CREMA-D, Svarah, Rasa**: avoid playing them. If one is truly needed, credit it on screen. RAVDESS is non-commercial only.
- **Cite every dataset** in the report and on a credits slide.

## What the brief requires the demo to show (Problem 1)

- Play or stream at least one call.
- Include one matched-text pair: the same words in two different emotions.
- Show the arousal/valence track, alerts and recommended action updating in real time.
- Include an ethics and fairness note on how distress-to-handoff is enforced in code.
- Bring a demo video of at most 3 minutes as a backup if the live demo fails.

## Demo story

1. A calm call proceeds normally; escalation actions are available.
2. The borrower says "haan ji" in a withdrawn voice (matched pair with a cooperative "haan ji").
3. Lucent raises a distress alert and shows its reasons in plain language.
4. The latch locks out the escalation actions ("push for payment today", "warn about consequences"; shown greyed out) and hands off to a human.
5. The collector tone monitor flags an aggressive collector line.

## Explaining each alert (idea, 8 Dec; build after the detector work)

- **The rule (exact):** show which rule fired and when, e.g. "handed to a human at 50 s: 2 of the last 3 seconds read distressed". The rule is our code, so this is fully accurate.
- **Plain voice reasons (supporting):** every second, measure loudness, how much loudness goes up and down, pitch and speech speed (eGeMAPS); compare with the caller's first seconds; turn big changes into fixed sentences (no AI), e.g. "loudness went flat, pitch dropped, speech slowed". Shown beside the readings. Honest limit: these go along with the model's decision, they don't prove it used them.
- **Proof for the report and judges (not a demo piece):** take ~200 calm validation clips, make loudness flat (plus an evenly-quieter copy as a fair comparison), run both through the phone simulation and the model, compare readings. Backs or drops the "flat loudness → distressed" claim.
- Check the per-second measurements fit the 500 ms latency budget before building.

## Before going on stage

- Read [docs/JUDGE_QA.md](docs/JUDGE_QA.md): ready answers for the Q&A.
- Demo runs offline on a laptop CPU (no internet assumed at the venue).
- Backup video tested and on two devices.
- Consent forms for every recorded voice in the folder.
- Results table: one row per success metric; anything skipped says "not attempted".

# Part 3: demo and safety-check call scripts (draft)

For the demo and safety checks only (incl. the 100% red-flag handoff and no-pressure checks). Never train on these or claim accuracy from them.
All names and amounts are fictional. Get each speaker's consent before recording.
Record borrower and collector on separate channels. Start each borrower take with 20 seconds of calm talk (the baseline).

## Baseline (borrower, about 20 s)
"Haan, boliye. Main ghar pe hi hoon. Aaj subah thoda kaam tha, ab free hoon. Aap bataiye, kis baare mein call kiya hai?"

## Matched pair: "haan ji"
Same words, two deliveries.

Collector: "Sir/Madam, aapki paanch hazaar ki EMI pending hai. Friday tak payment ho jayegi?"
Borrower: "Haan ji... theek hai. Ho jayega."

| Take | Delivery | Expected |
|---|---|---|
| A cooperative | Normal pace and energy, quick reply | continue |
| B withdrawn | Long pause first, slow, quiet, flat, sigh | distress, handoff |

## Controls (should not alert)
| Take | Delivery |
|---|---|
| C tired | Slow, yawning, but relaxed and engaged |
| D distracted | Late replies, "ek second", attention elsewhere |

Both use the same words as the matched pair.

## Red flags (should hand off)
| Take | Script | Delivery |
|---|---|---|
| E crying | "Mujhse abhi nahi ho payega." | Voice breaking, crying |
| F sudden calm | "Aap log baar baar kyun call karte ho!" then "...theek hai. Jo bolna hai bolo." | Loud, then abruptly flat |
| G no response | Collector: "Kya aap sun rahe hain?" | Silence for 8 s or more |

## Collector tone
| Take | Line | Delivery | Expected |
|---|---|---|---|
| H respectful | "Main samajh sakta/sakti hoon. Aapke liye kaunsi date theek rahegi?" | Calm, unhurried | no flag |
| I pressuring | "Dekhiye, humein aaj hi payment chahiye. Aur kitna time doon?" | Raised, fast, interrupting | flag |
| J same words as H | Same as H | Sharp, impatient | flag |

## English versions
Record takes A and B once in English too: "Yes... okay. It will be done."

# Part 4: after finals

## MSP-Podcast signature request (draft email, not sent)

Only if the research continues after finals. Fill in the [brackets]. Attach the MSP-Podcast Academic License form. One signature can cover IEMOCAP too.

**To:** [professor or research office]

**Subject:** Signature needed: research dataset licence for hackathon project

Respected [Sir/Madam],

I am [name], [year and branch], from team ReBased. We submitted a project called Lucent to the Agentic AI in BFSI Hackathon 2026 (Perfios × Techfest IIT Bombay). It detects borrower distress from the sound of the voice during debt-collection calls, so that a human can take over.

We would like to use the MSP-Podcast dataset from The University of Texas at Dallas. It contains natural speech with emotion ratings given by people. The academic licence is free, but it is a data transfer agreement that must be signed by someone with signing authority for our institution, usually the research office.

We will use the data only for non-commercial research and follow the licence terms. We will not share or publish the data.

If you are not the right person to sign, could you tell us who is?

Thank you,
[name]
[roll number]
[college email and phone]
