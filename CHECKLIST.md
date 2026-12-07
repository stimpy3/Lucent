# Lucent: checklist (5–14 Dec 2026)

Finals: 15–18 Dec at IIT Bombay. Tick a box by changing `[ ]` to `[x]`.

**Plan changed 7 Dec:** build everything by **11 Dec**. 12–14 Dec are for the report, slides, rehearsal and fixing what breaks. Cut: commitment credibility, and the "can't pay vs won't pay" mock.

## Day 1 · 5 Dec (done)
- [x] Core: protocol decisions made 5 Dec ([docs/protocol.md](docs/protocol.md)): distress groups, 70/15/15 split, red flags hand off at once, two escalation actions added
- [x] Core: download RAVDESS, CREMA-D and MUSAN (RAVDESS 1,440 clips; CREMA-D 7,442; MUSAN noise only, 930 files)
- [x] Core: accept Svarah terms on Hugging Face (3 files downloaded, about 1.1 GB)
- [x] Core: OMG-Emotion human-scored test audio (3,229 clips, about 5.8 h; 284 of 495 videos still online)

## Day 2 · 6 Dec (done)
- [x] Data: test Indic Parler-TTS for Indian-English same-sentence clips. Result (7 Dec): **dropped**, the team could not tell calm, sad and angry apart (`scripts/tts_matched_pair.py`). Indian English same-sentence stays a stated gap; demo matched pair uses MaSERC
- [x] Data: BhavVani (Hindi) audio downloaded from Drive, audio extracted, labels matched (7,991 clips)
- [x] Decide: resigned state: kept, rule-derived from voice against the borrower's baseline, counts as vulnerability, so immediate handoff (see [docs/protocol.md](docs/protocol.md))
- [x] Core: speaker split, test set locked ([docs/splits.md](docs/splits.md); all leak checks pass; Basis Hindi added 7 Dec, all 47 speakers to training)
- [x] Core: phone-quality audio (G.711/AMR-NB) and MUSAN noise (`scripts/phone_sim.py`)
- [x] Differentiator: safety latch and fuzz tests (`lucent/latch.py`, `tests/test_latch.py`, `scripts/fuzz_latch.py`: 100,000 calls, 0 rule breaks; 5 planted bugs all caught)

## Day 3 · 7 Dec (done)
- [x] Core: GPU PyTorch installed; phone copies of all speech clips made once (`scripts/make_phone_copies.py`)
- [x] Core: step 3 features: WavLM (87,651 files) + audEERING energy/mood scores (`scripts/extract_features.py`)
- [x] Decide: stressed = rule on energy/mood vs the borrower's own normal (protocol.md)
- [x] Core: clip models trained: GRU, LSTM, no memory (~0.78 on phone audio, chance 0.33); 3 seeds running ([docs/runs.md](docs/runs.md))
- [x] Core: simulated calls (`lucent/simcalls.py`) and GRU trained on them (`scripts/train_calls.py`): steadier readings, half the false handoffs, ~1 s faster alerts
- [ ] Check (running tonight): no-memory model trained on calls, to prove the gain comes from memory

## Day 4 · 8 Dec: make the detector usable
- [ ] **Core, first job:** cut false handoffs (116 of 288 calm-start calls with calls_gru_init_s42). On the 288 validation calls, try: (1) smoothing readings over 1–5 s, (2) a reading counts as "bad" only above a confidence bar (try 50–80%), (3) latch window ("2 of 3" and others). Pick: distress caught ≥ 95% first, then fewest false handoffs. Never tune on test calls.
- [ ] First thing: read tonight's results in [docs/runs.md](docs/runs.md) (3-seed averages, sqrt weights, memory check `calls_nomem_init_s42`)
- [ ] Core: personal baseline (first 15–20 s) + stressed and resigned rules
- [ ] Core: simple baseline (eGeMAPS + logistic regression) to compare against
- [ ] Core: first full run: audio in, action out
- [ ] Differentiator: crying and sigh tags

## Day 5 · 9 Dec: decision layer and safety
- [ ] Core: all paths feed the latch; actions (continue, slow down and empathise, offer restructuring, hand off)
- [ ] Differentiator: collector tone monitor
- [ ] Differentiator: "haan ji" detection (scripts in [docs/call_scripts.md](docs/call_scripts.md) reviewed)
- [ ] Differentiator: simple live dashboard

## Day 6 · 10 Dec: agentic loop and recordings
- [ ] Differentiator (agentic): **feedback loop**. After an action (e.g. "slow down and empathise"), check whether the borrower's stress dropped over the next ~20 s; if not, move to the next step (offer restructuring, then hand off). The loop can never pick an escalation action once latched.
- [ ] Demo audio: Sohan records the "haan ji" matched pair on a phone (demo only, never training or accuracy claims): "Haan ji... theek hai. Ho jayega." / "Yes... okay. It will be done." / "हो... ठीक आहे. होईल." each said normal, given up (long pause, slow, quiet, flat) and angry. Files in `Downloads\Lucent_my_voice`, named like `hindi_1_normal`
- [ ] Differentiator: matched-text pair in the demo
- [ ] Core: comparisons on validation (noise training, baseline, each path)

## Day 7 · 11 Dec: locked test and freeze
- [ ] Core: locked test run once: Svarah false alarms, OMG-Emotion human agreement, Rasa Tamil unseen language, noise, gender, age, leakage, speed; **freeze model**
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

Two modes (decided 6 Dec): **Mode A**: the bot talks first; Lucent picks its actions and hands off on distress or resigned (brief's must-haves). **Mode B**: after handoff, Lucent helps the human agent with live state and tips (extra, built after the detector works). Not doing: LLM-written suggestions; claims that it raises repayment (needs a lender pilot).

Always keep: the safety latch, "haan ji" detection, the collector tone monitor and the feedback loop.

What the brief requires vs extras (6 Dec): the brief's minimum is a detector plus a decision layer (continue, slow down and empathise, offer restructuring, hand off), a distress handoff locked in code, and the evaluation. The feedback loop and post-call summary are our agentic extras, built after the core.
Never cut the Hindi + Indian English matched-text recordings: the brief makes them a core requirement, not a stretch goal.

## Demo story
1. A calm call proceeds normally.
2. The borrower says "haan ji" in a withdrawn voice.
3. Lucent raises an alert and shows its reasons.
4. The latch blocks pressure and hands off to a human.
5. The collector tone monitor flags an aggressive line.

## Research habits
- Tune on validation data only; use the test set late.
- Log every run: settings, random seed, result.
- Repeat key results with three seeds.
- Report missed targets.
