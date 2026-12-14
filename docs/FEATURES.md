# Features

Every screen and widget of the call desk, how each one works, and what the words mean. Setup is in [README.md](README.md).

The desk is for a collections specialist at the (fictional) lender Lucent. **Ava** is the AI agent on calls; **Jordan Pike** is the signed-in specialist. Borrowers, loans and amounts are made up. There is no login and no database: reloading the page resets everything except promises, which the backend keeps when it is running.

## Two kinds of call

| Kind | What drives it | Has words? |
|---|---|---|
| **Scripted** (`R-101` …) | A script in `src/data/replay-calls.ts` gives each second a state. It runs through `src/lib/guard.ts`, a copy of the safety latch. No model is involved | Yes, a written transcript |
| **Live line** (`L-1`) | The backend runs the real model on a microphone or audio file | No. Only turns and states |

| Scripted call | Shows |
|---|---|
| R-101 Cooperative "haan ji" | A calm call that goes on |
| R-102 Angry, then settles | Anger slows the bot but does not hand off |
| R-103 Distress | Lock and handoff |
| R-104 Giving up | Resigned, for a borrower recorded as vulnerable |
| R-105 Sudden calm after anger | Red flag |
| R-106 Withdrawn "haan ji" | Same words as R-101, different outcome |

## On every screen (header)

| Widget | How it works |
|---|---|
| **Dev** (top left) | Opens the pipeline testing page |
| **Talk** | Opens the spoken call with Ava |
| Home, Live console, Promises, Borrower | Tabs. The numbers are live calls and outstanding promises; Borrower opens the last one viewed |
| **Ethics & fairness** | Note on how distress leads to handoff, what a state is, consent and limits |
| Live count and your status | Calls in progress; "Available" or the call you are on |
| **Handoff pop-up** | Appears over any screen when a call needs a person. It cannot be dismissed: **Take the call** or **Send to** a colleague. The longest-waiting call comes first |

## Live console (`/console`)

### Left: call list

| Widget | How it works |
|---|---|
| Start / Pause scripted calls | Plays all scripted calls at one record per second |
| **Same words, two outcomes** | R-101 and R-106 side by side: same sentence, different state, action and valence curve. Scripted, not model readings |
| All / Needs human / With staff | Filters. Calls needing a person sort first |
| Call row | Name, time, who handles it, state, **Locked**, **Tone**, and "scripted" or "live" |

### Centre: the call

| Widget | How it works |
|---|---|
| Header | Borrower, consent note, handler, call time, **Join call**, **Replay again** |
| Banners | Locked (with time and reason), pressuring collector tone, you or a colleague on the call |
| Live controls (live line) | **Start** / **Stop** the backend run, engine, device and `m`. In file mode, an audio player. **Use an audio file** sends a file to be the live line. **Check a collector recording** says whether the clip sounds pressuring; it never touches a latch |
| Transcript (scripted) | Borrower lines carry the state heard. A pressure line the latch stopped shows as **Blocked** and struck through |
| Turn list (live) | One row per thing said: time span, state, confidence |
| Whisper bar | Private guidance to Ava. It is only recorded; it never changes what Ava is allowed to do |
| Suggested lines (after joining) | Chosen by how the borrower sounds. A locked call offers nothing that asks for money |
| Say respectfully / pressuringly | Scripted calls only. Demonstrates the collector tone flag |
| Wrap-up | **Hand back to Ava** (not on a locked call), **Record promise**, **Resolve & end call** |

### Right: insights

| Widget | How it works |
|---|---|
| **Borrower sounds** | State from the latest speaking second. Model states show a confidence; stressed and resigned show the rule's reason instead |
| **Action** | All six actions. The dark one is in force; struck-through ones are blocked, with why |
| **Affect** | Arousal, valence and the three model probabilities over time. Gaps are silence; shading starts at the lock |
| **Update time** | Last, median and 95th percentile processing time. Live only; target under 500 ms |
| Turns (scripted) | Same turn list as above |
| Voice to state | An **illustration** of how voice measures lead to states. Not the model's weights |
| Borrower | Loan, instalment, overdue amount, days late |

## Home (`/home`)

| Widget | How it works |
|---|---|
| Greeting | How many calls Ava is on and how many wait for a person |
| Tiles | Live calls, locked to a person, promises due (today or overdue), open promises |
| Live calls | Those needing a person first, then by **escalation**: a bar of the distressed probability. Past the tick (50%) a second counts towards a handoff. Click a row to open it |
| Specialists on shift | Sample data |
| Calls by state | Latest state on each live call |

## Promises (`/tickets`)

A promise is what a borrower said they will pay. It is never treated as certain. A live call scores each one (`lucent/credibility.py`, in the report and ticket); the sample Promises page still shows **"not attempted"**.

| Widget | How it works |
|---|---|
| Group tiles | Needs human, Overdue, Due today, Upcoming, Kept or broken. Click to filter |
| Table / Board | Two views of the same list. Filters live in the URL |
| Detail panel | The words said, transcript lines, state when said, who recorded it, **Mark kept** / **Mark broken** |
| Record a promise (from a call) | Amount, due date, what was said; ends the call. A promise from a locked, distressed or resigned call, or one with sudden calm or an unanswered question, is saved as **needs human** |

## Borrower (`/account/[id]`)

| Widget | How it works |
|---|---|
| Header | Consent, **Vulnerable · no pressure**, link to a live call, reminder and call buttons. A vulnerable borrower gets no payment reminder, only a support call |
| Tiles | Overdue, days past due, monthly instalment |
| Contact history | How they sounded, latest first, including today's calls |
| Promises, restructuring options, profile | The borrower's record |

**Vulnerable** means recorded earlier, or locked to a person on any call today.

## Dev page (`/dev`)

Shows the inside of the pipeline from the browser's microphone, one update per second. Needs the backend. Nothing is saved. Every card has an **i** tooltip.

| Control | How it works |
|---|---|
| Start / Stop microphone | Browser noise removal and auto volume are off |
| Bot keeps asking to push for payment | Tests that the latch refuses |
| Vulnerable borrower | Tests that pressure is never allowed |
| **Ava speaks** | Plays a fixed line. Lines the latch forbids are greyed out. Your voice is not analysed while she talks. After a question, 8 s of silence is noted and blocks pressure |

| # | Card | Shows |
|---|---|---|
| 1 | Microphone waveform | The last 5 s of raw sound. Flat tops mean clipping |
| 2 | Telephone-line processing | Loudness from low to high pitch: recorded, and what the model hears |
| 3 | One-second updates | The 3 s window; only the newest second is scored |
| 4 | Is anyone speaking? | Loudness per 0.1 s against the voice threshold; pause detection |
| 5 | Sound tagger | Crying, sigh, cough and so on (only when the tagger's files are installed) |
| 6 | Speech encoder features | The numbers emotion2vec+ turns the sound into |
| 7 | Layer mix | How much our model uses each of three encoder layers |
| 8 | Projection to 128 numbers | What goes into the memory network |
| 9 | Call memory (GRU) | What it carries over, and what this second changed |
| 10 | Emotion outputs | Probabilities, arousal, valence |
| 11 | Distressed scaling | Before and after `m` |
| 12 | Reading sent to the latch | State, confidence, audio ok or why not, red flag |
| 13 | Rules for stressed and resigned | The rule's state and reason |
| 14 | Action ladder | Level and what it proposes |
| 15 | Safety latch | Open or locked, last 3 readings, calm count, reason |
| 16 | Action | Allowed and blocked actions |
| 17 | Turn state | The turn so far |
| 18 | Time per update | Total, encoder and network time |

Some cards are empty with `e2v-base` or `e2v-large`: they have no GRU of ours, arousal or valence.

## Talk to Ava (`/talk`)

A spoken call. With `SARVAM_API_KEY` in `.env`, Sarvam hears, words and speaks each reply, and your voice and words are sent to it. With `GROQ_API_KEY` too, Groq reads what each reply means, and gets its words. Without it (or with `--offline`) it needs speech recognition (`python -m lucent.asr small`) and Ava's audio files. The call is not saved; only the audio of the fixed lines is cached.

| Widget | How it works |
|---|---|
| Hindi / English | The language Ava speaks and listens for |
| Start / End call | Ava opens by asking when the payment will be made |
| **Pressure more** | Asks Ava to press for payment. Allowed only after 3 calm, confident seconds, never on a locked call or for an angry voice; a refusal is shown |
| **Calm down** | Withdraws that request. Always accepted |
| State tags | How you sound, locked or not, whether pressure is allowed |
| Conversation | Her lines with the reason, and your words **as heard** |

Speak, then pause for a second. While she talks you are not heard. Your words choose which line fits (cannot pay, later, a date, yes, a request for a person); how you sound decides what she may do. Staying silent for 8 s after a question is only noted; it changes nothing.

## How one second is processed

1. Take the newest second of audio.
2. **Is it speech?** If not, nothing is read. Only a long silence after a question can raise a flag.
3. Cut the last 3 seconds to telephone quality.
4. The encoder and GRU give P(calm, angry, distressed), arousal and valence.
5. Checks can add: poor audio, or a red flag.
6. Rules can show "calm" as stressed or resigned (shown only; actions go by the model).
7. The ladder **proposes** an action.
8. The safety latch **decides**.

## Terms

| Term | Meaning |
|---|---|
| **State** | How the borrower sounds. An estimate, not proof of feeling |
| Calm | Steady, engaged. Includes "cooperative" |
| Stressed | Rule: energy above their own normal, mood neutral or negative. Includes "evasive" |
| Angry | Model: loud, firm. Slows the bot but does not hand off by itself |
| Distressed | Model: shaky, breaking, crying |
| Resigned | Rule: quieter and lower in energy than their own normal |
| **Reading** | One second's result sent to the latch: state, confidence, audio ok, red flag |
| **Confidence** | The model's probability for the state it chose |
| **Unsure reading** | Missing, broken, or confidence below 50% |
| **Poor audio** | Clipped or dropping. Skipped, with no pressure meanwhile; 10 s in a row locks the call |
| **Bad reading** | Distressed or unsure. Two in the last three lock the call |
| **Safety latch** | The one piece of code every action passes through (`lucent/latch.py`) |
| **Locked / latched** | Only "hand off to a human" is possible, for the rest of the call. Nothing reopens it |
| **Handoff** | A person takes the call |
| **Red flag** | `sudden_calm` (anger, then much quieter calm) is shown and blocks pressure, without locking. `no_response` (8 s silent after a question) is only noted. `crying` locks: crying hands off through the crying add-on (adult crying, 2 speaking seconds in a row) |
| **Pressure action** | "Push for payment today", "warn about consequences". Needs 3 calm readings in a row at 70% or more, and never for a vulnerable borrower |
| Other actions | Continue, slow down and empathise, offer restructuring, hand off |
| **Action ladder** | Suggests slowing down, then restructuring if tension lasts. It can only suggest |
| **Turn** | One stretch of speech, ended by a 0.5 s pause |
| **Arousal** | Energy of the voice, −1 to 1 |
| **Valence** | Mood, −1 (negative) to 1 (positive) |
| **Vulnerable** | A borrower who must not be pressured |
| **Collector tone flag** | Marks the collector speaking aggressively. Advisory. Scripted on scripted calls; the recording check uses the emotion model |
| **Escalation (bar)** | The distressed probability |
| **m** | Factor on the distressed probability. Lower means fewer handoffs |
| **Engine** | Which encoder and model the server runs |
| **Speech recognition** | Sarvam (or Whisper, offline) turning speech into text, only for Ava's reply |
| **Intent** | What the words ask for: a person, more time, "cannot pay" and so on |
| **emotion2vec+** | Pretrained speech-emotion network used as the encoder |
| **WavLM** | The encoder of the older v1 model |
| **GRU** | Small neural network with memory of the call |
| **µ-law, 300–3400 Hz** | How a phone line codes and narrows sound |
| **Noise floor** | The quietest parts of the call; speech must be 6 dB above it |
| **Latency** | Time to process one second |
| **False handoff** | Handed off although there was no distress |
| **Caught** | Distressed calls that were handed off |
| **DPDP Act** | India's data protection law (2023) |
