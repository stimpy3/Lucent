# Architecture

How the demo on `demo/soumil` works. The full call desk is described in this file on `main`.

```
borrower's voice ─┬─ every second ─> telephone line ─> emotion2vec+ large ─> our GRU (remembers the call)
                  │                       ─> calm, angry, distressed, energy, mood
                  │                       ─> rules add stressed and resigned          ─> 5 scores
                  │                       ─> ladder proposes, latch decides, matrix picks the tone
                  │                                    │                    │
                  │                                hand off           tone and speed
                  │                                                         │
                  └─ when they pause ─> Whisper ─> words ─> Ollama model <──┘ ─> reply, spoken by the browser
```

**Words never reach the decision.** They go to the reply model only. `tests/test_api.py` checks that every record is the same with speech recognition off and with different words.

| File (in `backend/`) | Job |
|---|---|
| `lucent/model.py` | The telephone line, emotion2vec+ and our GRU |
| `lucent/pipeline.py` | `Call`: feed audio, get one record per second |
| `lucent/brief_states.py` | The stressed and resigned rules, and their scores |
| `lucent/flags.py` | Bad audio, no answer to a question, sudden calm after anger |
| `lucent/policy.py` | Action ladder: which action to ask for |
| `lucent/latch.py` | `CallGuard`: the safety latch every action passes through |
| `lucent/matrix.py` | Runs the ladder and latch, and turns the result into a tone and speed |
| `lucent/asr.py`, `lucent/llm.py` | Whisper; Ollama and Ava's fixed lines |
| `lucent/store.py`, `db/schema.sql` | Saving live calls |
| `lucent/tagger.py`, `lucent/cry_addon.py` | Crying and other sounds. Off unless their model files are present |
| `api/app.py`, `api/sessions.py` | The routes; the open calls |

## Every second

- Before the model, audio goes through a telephone line step (300–3400 Hz, 8 kHz, µ-law), as in training. The model sees the last 3 seconds.
- A 0.1 s frame counts as voice when it is 6 dB above the call's noise floor and never below −55 dBFS. Silent seconds are skipped: no reading, and the latch is not stepped.
- Seconds of clipped or dropping audio are skipped too, but the latch is told, and pressure stops at once.
- 8 silent seconds after a question raise a flag. So do three angry seconds followed at once by three calm ones, each 8 dB quieter.
- A pause of 0.5 s or more ends the borrower's turn. Ava answers after a full silent second.

## States and scores

| State | Source | Sounds like |
|---|---|---|
| Calm (includes cooperative) | model | steady, engaged |
| Angry | model | loud, firm, voice stays strong |
| Distressed | model | shaky, breaking, crying |
| Stressed (includes evasive) | rule | energy above their own normal, mood neutral or negative |
| Resigned | rule | quieter and lower in energy than their own normal |

- The model's three scores are probabilities, after distressed is multiplied by m = 0.4 and the three are scaled to add up to 1.
- The two rules compare the voice with the borrower's own first 15 speaking seconds (three 5 s parts, the odd one dropped). They count only while the model says calm. Their thresholds are starting values, not tuned.
- A rule's score is how close it is to firing: 0.5 is where it fires. It is not a probability, so the screens mark it "rule".

## The matrix

The full table is in [SPEC-demo.md](SPEC-demo.md#decision-matrix) and on the Matrix screen, which runs the same `Matrix` class as a live call.

1. **The ladder proposes.** Angry, stressed or resigned: slow down and empathise. Still tense after 20 speaking seconds: offer restructuring. It steps down after 10 calm seconds in a row, and pressure stays off for 60 more. When calm, it passes on what the agent wants. On a live call the agent always wants to ask for payment.
2. **The latch decides**, as below.
3. **The matrix picks the tone**, which goes to the reply model, and the speed at which the browser speaks.

## Safety latch

The promise: no input produces a pressure action once distress is detected.

- A reading is **bad** if it is distressed or unsure (missing, broken, confidence below 0.5).
- 2 bad of the last 3 readings closes the latch. A crying red flag closes it at once.
- Poor audio is not a bad reading, but 10 s of it in a row closes the latch.
- Resigned, sudden calm and no answer block pressure but do not close it (`LOCKING_STATES`, `LOCKING_FLAGS`). Whether they should is undecided. Anger alone never hands off.
- Pressure needs 3 calm readings in a row, each at 0.7 or more. A call marked vulnerable never allows it.
- A requested handoff, or any error inside the latch, closes it.
- Once closed, only `hand off to a human` is possible until the call ends. Nothing reopens it.

Crying is switched off while it is tested (`CRY_CUT = None`); the crying add-on works if its model files are present.

Proof: unit and property tests in `tests/test_latch.py`. The 100,000-call fuzz test was run on `main`; the rules in `latch.py` have not changed since.

## A live call

1. Ava greets the borrower and says the call is assisted by AI. The mic is ignored while she speaks.
2. After the borrower pauses for a second, the browser asks for a reply. Whisper hears the words, and the model writes a line in the current tone.
3. If the call locks while that line is being written, the line is thrown away.
4. A handoff happens on a lock, on the **Talk to a person** button, if the backend stops answering, or if the reply model fails. Ava stops mid-sentence, says one fixed line, and the model is never asked again. The person is simulated: the demo ends there.
5. 8 silent seconds after a question get one fixed "Are you still there?".

Limits: the reply model is small, so its wording does not always match the tone, and an instruction not to push is not a guarantee. The speed and the handoff do not depend on it.

## Endpoints

The browser reaches the backend (127.0.0.1:8765) through `/api/lucent`. Errors are `{"error": "..."}`.

| Endpoint | Does |
|---|---|
| `GET /health` | Engine, device, and whether the tagger and recogniser are on |
| `POST /talk` `{audio, history}` | Words heard and reply (Talk screen) |
| `GET /matrix`, `POST /matrix/run` `{inputs}` | The rows; a list of seconds run through the real rules |
| `POST /calls?pushy=&vulnerable=&save=` | New call with its own latch; returns `id` and the fixed lines. Only Chats sets `save` |
| `POST /calls/{id}/audio` | Raw 16 kHz float32 in, one record per new second out, each with a `trace` for Dev |
| `POST /calls/{id}/asked` | A question was asked: silence counts from here |
| `POST /calls/{id}/reply` | Ava's next line with its tone and speed, or `line: null` |
| `POST /calls/{id}/handoff` `{reason}` | Lock the call |
| `POST /calls/{id}/stop` | End the call |
| `GET /calls/latest` | The last saved call, or null |

The record types are in `frontend/src/lib/dev/types.ts`.

## Saving

Postgres 17 in Docker, port 5433, this machine only. Three tables: `call`, `call_second` (one row per second listened) and `transcript_line`. Audio is never saved. Writes wait in a queue on their own thread, so a stopped database never holds up a call.
