# Lucent: 10-day checklist (5–14 Dec 2026)

Finals: 15–18 Dec at IIT Bombay. Tick a box by changing `[ ]` to `[x]`.

## Day 1 · 5 Dec
- [x] Core: protocol decisions made 5 Dec ([docs/protocol.md](docs/protocol.md)): distress groups, 70/15/15 split, red flags hand off at once, two escalation actions added
- [x] Core: download RAVDESS, CREMA-D and MUSAN (RAVDESS 1,440 clips; CREMA-D 7,442; MUSAN noise only, 930 files)
- [x] Core: accept Svarah terms on Hugging Face (3 files downloaded, about 1.1 GB)
- [x] Core: OMG-Emotion human-scored test audio (3,229 clips, about 5.8 h; 284 of 495 videos still online)
- [ ] Differentiator: "haan ji" and collector scripts reviewed ([docs/call_scripts.md](docs/call_scripts.md), drafted)

## Day 2 · 6 Dec
- [ ] Data: test Indic Parler-TTS for Indian-English same-sentence clips (calm, angry, sad); keep only if emotions sound real; label "synthetic"
- [x] Data: BhavVani (Hindi) audio downloaded from Drive, audio extracted, labels matched (7,991 clips; speaker split still open, see protocol)
- [x] Decide: resigned state: kept, rule-derived from voice against the borrower's baseline, counts as vulnerability, so immediate handoff (see [docs/protocol.md](docs/protocol.md))
- [x] Core: speaker split, test set locked ([docs/splits.md](docs/splits.md); all leak checks pass; Basis Hindi added later only if access arrives before Day 5)
- [x] Core: phone-quality audio (G.711/AMR-NB) and MUSAN noise (`scripts/phone_sim.py`; self-test passes; noise taken from the clip's own split; AMR-NB is ~170 ms per clip, so pre-render training copies once before feature extraction)
- [x] Differentiator: safety latch and fuzz tests (`lucent/latch.py`, `tests/test_latch.py`, `scripts/fuzz_latch.py`: 100,000 calls, 0 rule breaks; 5 planted bugs all caught)

## Day 3 · 7 Dec
- [ ] Core: acoustic features, simple baseline, rough end-to-end run (audio in, action out)
- [x] Core: BhavVani (Hindi) audio extracted and labels matched (done early, 6 Dec; CMU-MOSEI dropped; see [docs/DATASETS.md](docs/DATASETS.md))
- [ ] Differentiator: simple live dashboard

## Day 4 · 8 Dec
- [ ] Core: WavLM features, arousal/valence labels, simulated calls
- [ ] Differentiator: personal baseline, crying and sigh tags

## Day 5 · 9 Dec
- [ ] Core: train the GRU; it beats the baseline on validation data
- [ ] Differentiator: collector tone monitor

## Day 6 · 10 Dec
- [ ] Core: thresholds set on validation data; all three paths feed the latch
- [ ] Differentiator: "haan ji" detection and matched-text pair
- [ ] Differentiator (agentic): **feedback loop**. After an action (e.g. "slow down and empathise"), check whether the borrower's stress dropped over the next ~20 s; if not, move to the next step (offer restructuring, then hand off). The loop can never pick an escalation action once latched.

## Day 7 · 11 Dec
- [ ] Core: comparisons (noise training, baseline, each path, adversarial head)
- [ ] Differentiator: record Hindi, tired and distracted calls
- [ ] Differentiator (Mode B, after the detector works): **tip card for the human agent**. Fixed lookup, no LLM: stressed and willing → ask IDEA questions, offer an extension; distressed or resigned → TEXAS, no payment ask, hardship options; angry → listen first, don't argue or threaten. Sources: Money Advice Trust TEXAS/IDEA, FBI stairway model (see [docs/JUDGE_QA.md](docs/JUDGE_QA.md))
- [ ] Differentiator (Mode B): **stairway step indicator**. "Still listening" vs "ready to discuss payment", from the stress trend (stress falling for a while → ready)
- [ ] Differentiator (Mode B): **RBI checks**. Warn on calls outside 8 a.m.–7 p.m. and on aggressive collector tone (RBI recovery-agent circular, Aug 2022)
- [ ] Differentiator (Mode B, mock): "can't pay vs won't pay" from a mock bank input (e.g. "income dropped"), labelled as a stand-in for real bank data

## Day 8 · 12 Dec
- [ ] Core: locked test run, Svarah false alarms, OMG-Emotion human agreement, Rasa Tamil unseen language, noise, gender, age, leakage, speed; freeze model
- [ ] Differentiator: commitment credibility prototype (no accuracy claim)

## Day 9 · 13 Dec
- [ ] Core: fix failures, keep the model frozen
- [ ] Differentiator: polish the demo
- [ ] Differentiator (Mode B): **handoff screen**. Bot call (Mode A) hands off; the human sees the bot's notes, the live state and tips (Mode B)
- [ ] Differentiator (agentic): **post-call summary**. After the call, write a case note for the human agent: states over time, alerts and their reasons, actions taken, handoff time, hardship flag. If an LLM writes it, use a small local open-source model (works offline, no undeclared paid API); it never changes the latch or the actions.

## Day 10 · 14 Dec
- [ ] Core: report and slides
- [ ] Differentiator: rehearsal and backup video

## Cut order if behind
1. Post-call summary (not in the brief)
2. Mode B extras (tip card, stairway indicator, RBI checks, can't/won't pay mock, handoff screen)
3. Commitment credibility
4. Adversarial head

Two modes (decided 6 Dec): **Mode A**: the bot talks first; Lucent picks its actions and hands off on distress or resigned (brief's must-haves). **Mode B**: after handoff, Lucent helps the human agent with live state and tips, so a new agent gets an experienced negotiator's instincts (extra, built after the detector works). Not doing: LLM-written suggestions; claims that it raises repayment (needs a lender pilot).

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
