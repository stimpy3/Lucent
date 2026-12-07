# Training runs log

Every run: settings, seed, result. **Validation only**; the test set has not been opened.
UAR = average of the recall for each state (calm, angry, distressed). Chance = 0.33.
CCC = agreement on energy (a) and mood (v), 1 = perfect. Mostly against audEERING's AI scores, so it is agreement with that model, not with humans.

## 7 Dec: first runs (`scripts/train_gru.py`, seed 42, defaults)
Settings: 3 s windows, batch 128, AdamW lr 1e-3, class weights calm 1 / angry 2.14 / distressed 1.35, stop after 6 rounds with no gain. Train 15,197 clips, val 3,143. About 10–25 min each on the RTX 3050.

| Run | Memory | Settings | Best round | UAR clean | Phone, no noise | Phone 20 dB | Phone 10 dB | Recall at 20 dB (calm / angry / distressed) | CCC a / v at 20 dB |
|---|---|---|---|---|---|---|---|---|---|
| gru_s42 | GRU | 299k | 8 | 0.820 | 0.797 | 0.789 | 0.755 | 0.69 / 0.89 / 0.79 | 0.89 / 0.65 |
| lstm_s42 | LSTM | 365k | 12 | 0.815 | 0.789 | 0.787 | 0.762 | 0.68 / 0.88 / 0.80 | 0.90 / 0.61 |
| nomem_s42 | none | 101k | 29 | 0.830 | 0.795 | 0.782 | 0.758 | 0.74 / 0.84 / 0.77 | 0.89 / 0.64 |

What it says:
- All three are about the same (~0.78 on phone audio, against 0.33 by chance). One seed only, so differences of 0.01 are noise; repeat with 3 seeds.
- Memory (GRU/LSTM) doesn't help **on these clips**: each acted clip holds one emotion for ~3 s, so there is no change over time to remember. Memory is meant for live calls, where the voice changes; that needs the simulated calls (Day 4) to test.
- GRU vs LSTM: same score, GRU is ~20% smaller. Supports keeping GRU.
- Noise costs about 4 points (0.80 → 0.76 from no noise to 10 dB).
- Calm is the weakest (0.69): the class weights may push too hard toward angry. Try softer weights on validation.
- The model leans most on WavLM layer 4 (weight ~0.5).

## 7 Dec: simulated calls (`lucent/simcalls.py`, `scripts/train_calls.py`)
A call = one person's clips stitched together: ~20 s calm, then calm / calm→angry→calm / calm→distressed / calm→angry→distressed. ~40–70 s. Validation: 24 people × 12 calls = 288 fixed calls, mobile line, no noise / 20 dB / 10 dB in turn. Training: 112 people, 2,000 fresh random calls per round. Stitched from saved features, so joins are sudden and WavLM never heard them; the audio-level demo call checks the real thing.
Scored once per second, fed into the real latch (`lucent/latch.py`).

Trial (48 calls without distress, clip GRU gru_s42 reading each second's last 3 s): the latch closed wrongly on **44 of 48** calls; the readings flip about 14 times a minute, and the latch's "2 of 3 bad windows" (bad includes confidence < 0.5) fires on that noise. This is the main problem to fix: memory (call-trained GRU), smoothing, and latch thresholds set on validation (Day 6).
Trial call training (1 short round, from gru_s42): distress calls caught 93%, median 3.4 s after the distressed part starts, but false latches still high.

Clip models scored on all 288 validation calls (each second judged from its last 3 s):

| Model | Second UAR | Recall calm / angry / distressed | Flips/min (beyond the true changes) | Distress calls caught | Median delay | Calls latched too early (false) |
|---|---|---|---|---|---|---|
| gru_s42 (clip) | 0.729 | 0.62 / 0.80 / 0.77 | 12.8 | 97% | 3.3 s | **233 / 288** |
| nomem_s42 (clip) | 0.760 | 0.75 / 0.80 / 0.74 | 8.5 | 97% | 3.1 s | **227 / 288** |

"Caught" counts only distress calls that were not already wrongly latched before the distressed part. The false-latch count is the headline problem: with these readings and the current latch numbers, about 4 in 5 calls are handed off before any distress. Distress itself is caught fast.

7 Dec, ~20:00: running the call GRUs and the 9 seed runs at the same time ran out of memory (Windows "paging file too small"; DataLoader shared memory failed). gru_s1 died at round 8, and both call runs died in round 1. Fix: one job at a time, call training loads data in the main process (float16), seed runs use 2 helper processes. All restarted in one chain.

## 7 Dec, night: 3 seeds, softer weights, and the memory check

### Clip models, 3 seeds each (val UAR on phone audio, mean of no noise / 20 dB / 10 dB)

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

### Memory check: is the call GRU's gain from memory, or just from training on calls?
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
