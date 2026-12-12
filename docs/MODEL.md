# Model and results

All numbers are on **validation** data. The test split has not been opened.

**The false-handoff numbers below were measured on 9 Dec, before these changes, not re-tested yet** (telephone-line step on live audio, minimum voice loudness, the 10 Dec latch rules). Re-run `run_live_calls` before quoting them for the current code.

## Current model

`calls_e2v_s42`: a small GRU with memory across the call, on emotion2vec+ large features, run with **m = 0.4**.

- **Training:** first on single clips, then on practice calls built by joining one person's clips (random calm opening, then calm, angry, distressed or angry-then-distressed).
- **Targets:** state from dataset labels; arousal and valence from the audEERING model (AI scores, not human ratings) plus OMG-Emotion's human ratings.
- **Class weights** make rare states count more, which also makes the model say "distressed" too often. **m** scales the distressed probability down after the fact to correct for that.
- **Audio:** noise (MUSAN), 300–3400 Hz band, G.711 or AMR-NB codec.

## Results

Practice calls are a **false handoff** if handed off before any distress. **Caught** counts audible distress: calls built from clips that most human listeners heard as calm are left out.

288 fresh calls, scoring fixed before the run (9 Dec):

| Engine | m | False handoffs | Caught |
|---|---|---|---|
| **Ours on emotion2vec+ features** | 0.4 | **11.5%** (9 Dec, not re-tested) | **97.9%** |
| emotion2vec+ as downloaded | 0.013 | 14.9% | 98.8% |
| v1 (WavLM + GRU) | 0.28 | 33.0% | 100% |

Target: at most 12.5% false (aim 10%) with at least 95% caught.

Read this with care: m = 0.4 was chosen by looking at an earlier call set, and a stricter rule fixed beforehand picked m = 2.0, which gives 25.7% false. The margin is small and only 24 people are in validation.

| Other measures | Value |
|---|---|
| UAR, single clips on phone audio (chance 0.33) | 0.805 |
| UAR, per second on calls | 0.886 |
| Baseline: eGeMAPS + logistic regression (clips) | 0.552, against 0.776 for v1 |
| False handoffs after 60–120 s of anger, no distress | **23%** (without memory: 45%) |
| Latency per update, laptop CPU | **702 ms** median, over the 500 ms target (GPU 48 ms) |
| Safety latch fuzz test | 100,000 calls, 0 rule breaks |

## Not measured yet

The locked test run, arousal/valence CCC for the current model, the matched-text and text-only comparison, the fairness breakdown for the current model, Tamil (unseen language), and real voices beyond one person.

## Limits

- Distress that sounds the same as calm cannot be detected. 56% of CREMA-D "sad/fear" training clips sound calm to human listeners.
- Training data is mostly acted and is not from collection calls. On natural speech, v1 separated sad from neutral/happy far less well (AUC 0.77) and read calm people as distressed more often.
- Results differ a lot between people. Hindi rests on 2 validation speakers and moves widely between call sets.
- Long anger drifts into a distressed reading.
- Sneezes, sniffs and sighs are often read as angry.

## What we tried

| Tried | Outcome |
|---|---|
| GRU vs LSTM vs no memory on clips | Tied (about 0.776) |
| Memory on whole calls | Halves flip-flops and false handoffs: kept |
| Fixed-length calm opening in practice calls | Model learned the timing; openings are now 5–60 s |
| Latch tuning on 288 calls | Overfits (89% caught on unseen people); latch unchanged |
| Speaker normalisation, equal weight per person, dropping noisy labels, natural calm speech | No gain on v1 |
| Training on long anger | No gain |
| Live mic with v1 | Calm voice read as distressed; cause is acted training data (room echo adds some). Led to emotion2vec+ |

## Sound tagger

EfficientAT `mn10_as`. All sounds are display only: the crying red flag is off (`CRY_CUT = None`) while it is tested. On validation clips, with at most 1% false alarms on calm speech, it catches 96% of crying, 84% of screaming and 82% of sighs. Cut-offs were picked and scored on the same clean clips, so this is optimistic. Not yet checked on phone audio, and the false handoffs above were measured without it. On Ava's synthetic speech, clean and through the phone line, crying scored at most 0.0008.

## Reproducing

Needs the datasets in `backend/data/` ([DATASETS.md](DATASETS.md)). Run from `backend/` with `python -I scripts/<name>.py`. Saved outputs are in `backend/results/`.

| Step | Scripts |
|---|---|
| Get and prepare data | `fetch_*`, `extract_basis`, `extract_bhavvani_audio`, `split_omg_by_video` |
| Split and phone copies | `make_splits`, `make_phone_copies` (`phone_sim`) |
| Features | `extract_features` (WavLM, audEERING), `extract_e2v` (add `--live` to cut them as a live call does; folder `e2v_large_live`) |
| Train | `train_gru` (clips), then `train_calls` (calls). For emotion2vec+ features set `LUCENT_FEATS=e2v_large` |
| Score live | `run_live_calls`, `rescore_live_calls` |
| Results table | `evaluate` (`--split val`; `--split test --final` once) |
| Baseline | `egemaps_baseline` |
| Diagnostics | `check_*`, `explain_calm_errors`, `why_spknorm`, `compare_call_models`, `confirm_lean`, `tune_latch`, `test_personal_baseline` |
| Latch | `fuzz_latch` |
| Report PDF | `make_report` (needs `backend/models/*/results.json`) |
