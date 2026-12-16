# Architecture

How the demo on `main` works (built on `demo/soumil`). Values here are the ones in the code on 15 Dec. The full call desk is described in this file at commit `4b29ad2`.

```
borrower's voice ─┬─ every second ────────────────> emotion2vec+ large ─> our GRU (remembers the call)
                  │                       ─> calm, angry, distressed, energy, mood
                  │                       ─> rules add stressed and resigned          ─> 5 scores
                  │                       ─> ladder proposes, latch decides, matrix picks the tone
                  │                                    │                    │
                  │                                hand off           tone and speed
                  │                                                         │
                  └─ when they pause ─> Whisper ─> words ─┬─> Ollama model <┘ ─> reply, spoken by the browser
                                                          └─> tickets ─> read back, a yes, saved
```

**Words never reach the scores, the tone or pressure.** (The one line about consequences needs both: a second refusal in words, and a calm voice the latch has already cleared for pressure.) They are used for Ava's replies and for tickets. With the Sarvam Ava they can also send a call to a person (asking to stop, or refusing the latest date). Three things keep the rest so:

- The files that decide (`model`, `pipeline`, `brief_states`, `flags`, `policy`, `latch`, `matrix`, `profiles`) cannot import the ones that see words. `tests/test_matrix.py` checks this.
- `tests/test_api.py` checks that every record is the same with speech recognition off and with different words.
- Silence is counted after every line Ava says, not only after questions. Until 13 Dec it depended on a "?" in her line, which depended on the words.

| File (in `backend/`) | Job |
|---|---|
| `lucent/model.py` | emotion2vec+, our GRU and the optional telephone-line step |
| `lucent/flow.py`, `lucent/dialog.py`, `lucent/closing.py`, `lucent/credibility.py` | The turn as a graph; the Hindi and English Ava's rules; commitment credibility |
| `lucent/sarvam.py`, `lucent/groq.py`, `api/ava.py` | The Hindi and English Ava's speech and reply reading |
| `lucent/pipeline.py` | `Call`: feed audio, get one record per second |
| `lucent/brief_states.py` | The stressed and resigned rules, and their scores |
| `lucent/flags.py` | Bad audio, no answer to a question, sudden calm after anger |
| `lucent/policy.py` | Action ladder: which action to ask for |
| `lucent/latch.py` | `CallGuard`: the safety latch every action passes through |
| `lucent/matrix.py` | Runs the ladder and latch, and turns the result into a tone and speed |
| `lucent/profiles.py`, `db/borrower.sql` | The three made-up borrowers, their traits and what each changes |
| `lucent/asr.py`, `lucent/llm.py` | Whisper; Ollama and Ava's fixed lines |
| `lucent/tickets.py` | Ticket types, sorting words into them, dates, the read-back and the yes |
| `lucent/store.py`, `db/schema.sql` | Saving live calls and tickets |
| `lucent/tagger.py`, `lucent/cry_addon.py` | Crying and other sounds. Off unless their model files are present |
| `api/app.py`, `api/sessions.py` | The routes; the open calls |

## Every second

- The model sees the last 3 seconds. The telephone-line step used in training (300–3400 Hz, 8 kHz, µ-law) is **off** since 13 Dec; `LUCENT_PHONE=1` turns it on.
- The first 2 spoken seconds cannot lock the call, count towards pressure or set the tone (`WARMUP_S`). A distressed reading in them still ends pressure for the call, and Ava treats their state as heard, not as calm, so the warm-up only ever makes her gentler. Crying still locks at once.
- Ava checks again just before speaking: a push or a latest date the latch has withdrawn meanwhile is replaced by the empathise line. A sentence from either reply model with a threat, with urgency while pressure is closed, or that addresses the borrower as a woman in Hindi, is replaced too (`agent.safe`, a word list: it catches the plain cases, not every one).
- A 0.1 s frame counts as voice when it is 6 dB above the call's noise floor and never below −55 dBFS. Silent seconds are skipped: no reading, and the latch is not stepped.
- Seconds of clipped or dropping audio are skipped too, but the latch is told, and pressure stops at once.
- 8 silent seconds after Ava speaks raise a flag. So do three angry seconds followed at once by three calm ones, each 8 dB quieter.
- A pause of 0.5 s or more ends the borrower's turn. Ava answers after a full silent second.

## States and scores

| State | Source | Sounds like |
|---|---|---|
| Calm (includes cooperative) | model | steady, engaged |
| Angry | model | loud, firm, voice stays strong |
| Distressed | model | shaky, breaking, crying |
| Stressed (includes evasive) | rule | energy above their own normal, mood neutral or negative |
| Resigned | rule | quieter and lower in energy than their own normal |

- The model's three scores are probabilities, after distressed is multiplied by m = 0.7 (0.4 until 13 Dec, not re-measured) and the three are scaled to add up to 1.
- The two rules compare the voice with the borrower's own first 6 speaking seconds (three 2 s parts, the odd one dropped). They count only while the model says calm. Their thresholds are starting values, not tuned.
- A sigh or heavy breathing heard in the last 3 spoken seconds, with distressed already at 35% or more, makes that second read distressed (`SOUND_HELP_MIN`, untuned; needs the sound tagger's weights).
- A rule's score is how close it is to firing: 0.5 is where it fires. It is not a probability, so the screens mark it "rule".

## The matrix

The full table is in [SPEC-demo.md](SPEC-demo.md#decision-matrix) and on the Matrix screen, which runs the same `Matrix` class as a live call.

1. **The ladder proposes.** Angry, stressed or resigned for 3 speaking seconds in a row: slow down and empathise (1–2 s spikes stay at `continue` without pressure or a cooldown). Still tense after 20 speaking seconds: offer restructuring. Still tense for 20 more speaking seconds without calming down (40 s total): hand off to a human. It steps down after 10 calm seconds in a row, and pressure stays off for 60 more. When calm, it passes on what the agent wants. On a live call the agent always wants to ask for payment.
2. **The latch decides**, as below.
3. **The matrix picks the tone**, which goes to the reply model, and the speed at which the browser speaks.

### The borrower's profile

A second input to the matrix, beside the voice. It is stored facts only, never anything said.

| Trait | From | Changes |
|---|---|---|
| Senior | Age 60 or more | Every tone and the greeting at 0.85 of the speed, never under 0.75 |
| Unlikely to pay | 2 or more broken promises | Firm wording once pressure is open, to the point before. Latest pay date 5 days, not 10 |
| HNI | Segment `hni` | **Switched off** (`HNI_ON = False`). The code and tests stay: a person after 8 tense speaking seconds in a row |
| Vulnerable | Recorded on the borrower | Never pressure, not asked for a pay day, no pay-by date. Wins over anything that asks harder |

A profile may make Ava gentler or ask for a person sooner. It never opens pressure earlier or locks later than no profile (tested over random runs), and `latch.py` did not change. Each borrower's greeting, loan facts and notes go to the reply model only; their history is shown on screen and kept out of the prompt.

## Safety latch

The promise: no input produces a pressure action once distress is detected.

- A reading is **bad** for the lock if it is distressed at 0.7 or more, or if it cannot be judged: missing, broken, or unsure (confidence below 0.5) with distressed as the best guess (15 Dec; before, any distressed or unsure reading).
- 3 bad of the last 5 readings closes the latch. A crying red flag closes it at once.
- **Notice first, off by default (`LUCENT_NOTICE=1`):** 3 of the last 5 distressed or unsure readings, at any confidence, tell a person and end pressure and the latest date while Ava keeps talking; the latch closes at 6 bad of the last 8. A call with a notice leaves a ticket marked for a person.
- Poor audio is not a bad reading, but 10 s of it in a row closes the latch.
- Resigned, sudden calm and no answer block pressure immediately without closing the latch on the first window (`LOCKING_STATES`, `LOCKING_FLAGS`). Prolonged tension (angry, stressed or resigned for 20 speaking seconds at `slow down` plus 20 more at `offer restructuring`, 40 s total without 10 calm seconds) proposes `hand off to a human`, which closes the latch.
- Pressure needs 5 calm readings in a row, each at 0.7 or more. A call marked vulnerable never allows it.
- One distressed reading (confidence 0.5 or more) ends pressure for the rest of the call, however calm the voice sounds afterwards. It does not close the latch, so it adds no handoffs, at any confidence from 0.5 (below the 0.7 the lock needs). Ava also stops offering a latest date (14 Dec). Unsure readings do not count. A distressed one in the first 2 spoken seconds does (15 Dec).
- A requested handoff (the button, or the matrix for an HNI who stays tense), or any error inside the latch, closes it.
- Once closed, only `hand off to a human` is possible until the call ends. Nothing reopens it.

Crying is switched off while it is tested (`CRY_CUT = None`); the crying add-on works if its model files are present.

Proof: unit and property tests in `tests/test_latch.py`, and `tests/test_latch_proof.py` walks every state the latch can reach against every kind of input.

## A live call

1. You choose one of the three borrowers on Chats; one call can be on at a time. Ava greets them by name and says the call is assisted by AI. The mic is ignored while she speaks, unless the line can be [talked over](#talking-over-ava).
2. After the borrower pauses for a second, the browser asks for a reply. Whisper hears the words, and the model writes a line in the current tone.
3. If the call locks while that line is being written, the line is thrown away.
4. A handoff happens on a lock, on the **Talk to a person** button, if the backend stops answering, or if the reply model fails. Ava stops mid-sentence, says one fixed line, and the model is never asked again. A popup stays until someone takes the call or sends it on, and a red banner stays after it. The person is simulated: the demo ends there.
5. 8 silent seconds after Ava speaks get a fixed "Are you still there?". After two without an answer she says goodbye and the call ends.
6. However it ends, the call leaves a ticket.

## What the Chats screen shows

Beside a live call. It only draws what the backend sent; no rule lives in the browser.

| Card | From each second's record |
|---|---|
| Borrower sounds | The five `scores`, `arousal` (energy), `valence` (mood) |
| Action and tone | `allowed` and `action`: all six actions, the blocked ones struck through. Then `tone`, speed and `reason` |
| Voice over time | Energy, mood, calm, angry, distressed (after the distress scaling). Gaps are silence, shading starts at the lock. Time is seconds listened, not the chat's clock |
| Turns and timing | Red flags with the second first raised, one row per `turn`, and last, median and 95th percentile `ms` against 500 ms |

A **Profile** card shows who is being called, what their profile changes and their earlier contacts.

The graph and turn list keep the last 300 seconds, and a call reloaded from the database has neither. Components: `frontend/src/components/Chats/`.

## Tickets

1. A lock is checked first: a locked call agrees no ticket.
2. The same small model sorts what the borrower said into a type and copies any words for a day. Code turns them into a date. A question becomes a ticket only if it asks for something.
3. Ava reads the ticket back in a fixed line and asks "Shall I note that?". Only a plain yes straight after it saves the ticket and ends the call. She never grants anything: for an extension or smaller instalments, a person decides.
4. There is one open ticket per borrower and type, and a later call updates it. A handoff always gets its own.
5. It is marked "needs a person" if a person must act, or if the borrower sounded distressed, resigned or suddenly calm. That is the only place where the two sides meet, and it goes one way: from the voice to the ticket.

Types, closing dates and their reasons: [SPEC-demo.md](SPEC-demo.md#tickets).

### The turn, as a graph

Each thing the borrower says goes once through a LangGraph graph (`lucent/flow.py`). Each box lists the only boxes it may go to, every edge is a rule in code, and there is no box for a handoff.

```
listen ─┬─> agreed        yes to the read-back: save the ticket, goodbye
        ├─> read_again    yes, but to something else
        ├─> not_noted     no
        └─> sort ─┬─> talk          nothing to note: the reply model answers
                  ├─> ask_day       will pay, no day
                  ├─> last_date     wants longer than the lender allows
                  ├─> read_back     a ticket, waiting for a yes
                  └─> offer_person  the call is going in circles
```

- **Latest date:** 10 days from the call (`LATEST_DAYS` in `lucent/llm.py`; 5 after broken promises, none for a vulnerable borrower), offered once, and only while the action is "continue" or "push for payment today". A "no" to it asks for an extension, for a person to decide.
- **Going in circles:** after four replies that reach no new step (asking the day, offering the latest date, reading a ticket back), Ava offers a call from a person, once. It is a ticket, not a handoff.
- **Memory and privacy:** LangGraph keeps nothing between turns, and its tracing is forced off so the words stay on the laptop.

Limits: the reply model is small, so its wording does not always match the tone, and an instruction not to push is not a guarantee. The speed and the handoff do not depend on it.

## Talking over Ava

- While Ava says an ordinary line, 0.3 s of speech on the mic stops her; the half second before is kept, so no first word is lost. The opening (it carries the recording notice), the handoff and goodbyes are never cut. A switch on Talk and Chats turns this off; use headphones, or she hears herself. Otherwise nothing is analysed while she speaks.
- The screen or phone only reports the cut (`POST /calls/{id}/interrupted`). The backend counts it as a talk-over if 1 s or more of speech follows within 3 s. Timing and loudness only, never words.
- **Two talk-overs within 60 s** of each other: the tone becomes "let them finish" (no asking for money; a resigned, offer or check-in tone stays) and pressure closes until 60 calm speaking seconds after the latest one. It never locks or hands off, never changes a voice score or the credibility score, and never allows anything that was not allowed without it (tested over random calls).
- The values are untuned starting points. Spec: [SPEC-barge-in.md](SPEC-barge-in.md).

## A phone call

`python -m phone` (from `backend/`, with the backend running) lets a real phone call Ava. A softphone on the same Wi-Fi (Linphone) logs in to the laptop and dials `ava`. The call is the same as a Chats call, run through the same routes: Ava's voice on the call is Sarvam's when the backend sends it, else Kokoro or the Mac's voice.

1. `backend/phone/sip.py` is a small SIP phone: it accepts any login, answers an INVITE, and carries G.711 mu-law audio over plain RTP, 8 kHz, in 20 ms packets, as 16-bit samples. One call at a time. No encryption and no login check: a trusted network only.
2. Half a second of the caller's audio at a time goes to `/calls/{id}/audio`, turned to 16 kHz. A pause after speech asks `/reply`. A lock calls `/handoff`.
3. Ava's lines are made by Kokoro in its own process (`tts_worker.py`, the python of `.venv-tts`), about a second for a reply, then sent down the call. The Mac's `say` is the fallback.
4. The caller is not sent to the backend while Ava speaks, except that a caller who is loud for 0.3 s cuts an ordinary line off, and the last half second is sent with their words. The opening, the goodbye and the hand-off line are never cut. See [Talking over Ava](#talking-over-ava).
5. The call is marked `phone`. The Chats page lists the newest one, opens it by itself, and follows it with `GET /calls/{id}/follow`: new records and lines since the last ask, and whether it ended. It only reads.

## Endpoints

The browser reaches the backend (127.0.0.1:8765) through `/api/lucent`. Errors are `{"error": "..."}`.

| Endpoint | Does |
|---|---|
| `GET /health` | Engine, device, and whether the tagger and recogniser are on |
| `POST /talk` `{audio, history}` | Words heard and reply (Talk screen) |
| `GET /borrowers` | The three, with their traits and what each changes |
| `GET /matrix`, `POST /matrix/run` `{inputs, borrower}` or `{inputs, profile}` | The rows; a list of seconds run through the real rules, with no profile, a borrower's or a made-up one, never saved |
| `POST /calls?pushy=&vulnerable=&save=&borrower=` | New call with its own latch; returns `id`, the fixed lines, `borrower`, `overdue` and the greeting's `speed`. Only Chats sets `save` |
| `POST /calls/{id}/audio` | Raw 16 kHz float32 in, one record per new second out, each with a `trace` for Dev |
| `POST /calls/{id}/asked` | Ava finished a line: silence counts from here |
| `POST /calls/{id}/interrupted` | Ava was cut off: counted as a talk-over if speech follows |
| `POST /calls/{id}/reply` | Ava's next line with its tone and speed, or `line: null`. `ended` = it was the goodbye |
| `POST /calls/{id}/handoff` `{reason}` | Lock the call; returns its ticket |
| `POST /calls/{id}/stop` | End the call; returns its ticket |
| `POST /calls?phone=1` | A call from the phone bridge. Only the bridge sets it |
| `GET /calls/phone` | The newest phone call, live or just ended, or null |
| `GET /calls/{id}/follow?records=&lines=` | What that call has produced after the first `records` and `lines`, whether it ended, and its ticket. Read only |
| `GET /calls/latest?borrower=` | The last saved call, of that borrower if named, with its ticket, or null |
| `GET /tickets` | Every ticket with its history, or null if the database is stopped |
| `POST /tickets/{number}/close` | Close a ticket |

The record types are in `frontend/src/lib/dev/types.ts`.

## Saving

Postgres 17 in Docker, port 5434, this machine only. Six tables: `borrower` (written by the backend at each start), `call`, `call_second` (one row per second listened), `transcript_line`, `ticket` and `ticket_event` (a ticket's history). Audio is never saved. Writes wait in a queue on their own thread, so a stopped database never holds up a call. Six made-up tickets, numbers 1 to 6, get fresh dates each time the backend starts; real ones start at 101.

## Hindi, English and the Talk screen

- **Ava speaks Hindi and English through Sarvam** when `SARVAM_API_KEY` is set (environment or `.env` at the repository root); `GROQ_API_KEY` lets Groq read the replies. The borrower's **audio and words then leave the laptop**. Without a key, or with `python -m api --offline`, the English Ava on Ollama runs. Code: `api/ava.py`, rules in `lucent/dialog.py` and `lucent/closing.py`. With a Sarvam key, each step has a backup: Sarvam, then Groq, then the Ollama model (which words English lines only; a Hindi line falls back to the fixed one). Groq reads the replies first, then Sarvam, then Ollama. Whisper hears if Sarvam cannot.
- **Latest date:** every borrower has a last date the money is due (10 days; 5 after two broken promises; none for a vulnerable borrower). If they keep pushing it out, the Sarvam Ava offers that date once; refusing it hands the call to a person.
- **Talk (`/talk`)** needs Sarvam; the app opens on Chats (`/` redirects there). It shows the borrower and language, the call's route, what the voice reads, the latch ladder and the end-of-call report. It runs on the same calls as Chats (`/calls`, `/reply`, `/handoff`, plus `/calls/{id}/mode` for the pressure switch). The backend's `POST /talk`, the old plain conversation, is not used by a screen.
- **Commitment credibility** (`lucent/credibility.py`): on a promise to pay, from the voice only. Start 50 of 100; calm for 8 seconds in 10 +20, stressed -10, angry -10, possibly resigned -20; divided by 100. Not scored if distressed or locked. We chose the points and nothing has checked them against payments. Kept on the ticket with the seconds heard per state.
