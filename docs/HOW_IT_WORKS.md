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
| Stressed | Tense, hesitant. Also covers "evasive" | From energy and mood numbers |
| Angry | Loud, firm, voice stays strong | Trained (angry clips) |
| Distressed | Shaky, breaking, crying | Trained (sad, fear clips) |
| Resigned | Has given up: quieter, flatter, slower than **their own** first 15–20 s | A rule, not trained (no data labels it) |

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
- Weak spot: only 7 Hindi training voices. Basis Global Emotions (47 Hindi speakers) is requested; added only if it arrives before Day 5.

## 9. Making clean clips sound like real calls

Our clips are studio-clean. Real calls are not. `scripts/phone_sim.py` does:

1. Adds background noise (MUSAN): 20 dB = a little, 10 dB = a lot. Test clips only get noise the model never trained on.
2. Cuts the sound to the phone band (300–3400 Hz).
3. Runs it through a phone codec: **G.711** (landline) or **AMR-NB** (mobile).

Each test clip always gets the same noise, so scores are repeatable. Listening samples: `Downloads\Lucent_phone_samples`.

## 10. The model (planned)

- **WavLM** turns audio into numbers (it already understands speech).
- A small **GRU** on top learns states and energy/mood. Only this small part is trained.
- Energy/mood training numbers: mostly from the **audEERING** model (an AI listening to our clips), plus **human** numbers from OMG-Emotion.
- Crying and sigh detector tuned on Nonspeech7k and VocalSound.
- Baselines to beat: simple eGeMAPS model, text-only model.

## 11. What we report

Accuracy on new people (UAR, CCC), distress caught at 5% false alarms, fairness by gender and age, clean vs noisy, unseen language (Tamil), speed, and **100% no pressure after distress**.
Golden rule for judges: outputs are **estimates, not proof**.

## 12. Status (6 Dec)

| Done | Next |
|---|---|
| All data downloaded | Indian-English synthetic voices (Indic Parler-TTS) |
| Split locked, leak checks pass | Review "haan ji" and collector scripts |
| Phone + noise simulator works | Day 3: features, simple baseline, first end-to-end run |
| Safety latch + fuzz tests: 0 rule breaks | |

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
| `lucent/latch.py` | Safety latch and action gate |
| `tests/test_latch.py` | Latch tests (needs `pytest` and `hypothesis==6.130.0`; newer Hypothesis is blocked by Windows Application Control on this laptop) |
| `scripts/fuzz_latch.py` | 100,000-call fuzz test |
