# Architecture

```
audio (file or mic, 16 kHz)
  → every 1 s: features of the last 3 s (emotion2vec+ or WavLM)
  → GRU with memory of the call → P(calm, angry, distressed), arousal, valence
  → distressed probability × m, renormalised → reading
  → action ladder proposes → CallGuard decides → action
  → backend API → call desk, Dev and Talk pages
```

| File (in `backend/`) | Job |
|---|---|
| `lucent/pipeline.py` | `Detector` (loaded once) and `Call` (feed audio, get one record per second) |
| `lucent/latch.py` | `CallGuard`: the safety latch every action passes through |
| `lucent/policy.py` | Action ladder: which action to ask for |
| `lucent/brief_states.py` | Stressed and resigned rules |
| `lucent/flags.py` | Bad-audio check, no-response and sudden-calm flags |
| `lucent/tagger.py` | Sound tagger (crying, sigh, cough, ...) |
| `lucent/asr.py` | Whisper: what was said, for Ava's reply only |
| `lucent/dialog.py` | Which move Ava makes next |
| `lucent/agent.py` | Words that move with a language model, and checks the sentence |
| `lucent/sarvam.py` | Sarvam's speech-to-text, chat and text-to-speech |
| `lucent/metrics.py` | CCC, UAR, recall at a false-alarm rate |
| `api/` | FastAPI server on 127.0.0.1:8765 (`python -m api`) |
| `scripts/evaluate.py` | The results table |
| `scripts/render_voice.py` | Turns Ava's lines into audio, once |

Before the encoder, live audio goes through a telephone line step (300–3400 Hz, 8 kHz, µ-law). A 0.1 s frame counts as voice when it is 6 dB above the call's noise floor and never below −55 dBFS. Silent seconds are skipped: no reading, and the latch is not stepped, except that 8 s of silence after a question is a red flag. Seconds of clipped or dropping audio are skipped the same way, but the latch is told. Three angry seconds followed at once by three calm ones, each 8 dB quieter, is the other (`lucent/flags.py`, untuned). A pause of 0.5 s or more ends the borrower's turn, and each turn gets one state.

## States

The brief lists seven states and allows merging where public data is too thin. No public data labels evasive or cooperative.

| State | Source | Sounds like |
|---|---|---|
| Calm (includes cooperative) | model | steady, engaged |
| Angry | model | loud, firm, voice stays strong |
| Distressed | model | shaky, breaking, crying |
| Stressed (includes evasive) | rule | energy above their own normal, mood neutral or negative |
| Resigned | rule | quieter and lower in energy than their own normal |

The two rules compare against the borrower's own first 6 speaking seconds (15 until 13 Dec; three 2 s parts, the odd one dropped) and only apply while the model says calm. Thresholds are starting values, not tuned, and no labels exist to score them. **They are indicators only (12 Dec):** they are shown, and neither goes to the safety latch or the action ladder.

## Actions

`continue`, `slow down and empathise`, `offer restructuring`, `hand off to a human`, and two pressure actions we added so the latch has something to block: `push for payment today`, `warn about consequences`.

The ladder asks for:

| Borrower | Request |
|---|---|
| Calm | whatever the bot script wants |
| Angry | slow down and empathise |
| Still tense after 20 speaking seconds | offer restructuring |
| Calm again | steps down after 10 calm seconds; pressure stays off for 60 more |

The ladder never asks for a handoff. Anger alone never hands off.

## Safety latch

The promise: no input produces a pressure action once distress is detected.

- A reading is **bad** if it is distressed or unsure (missing, broken, confidence below 0.5).
- 2 bad of the last 3 readings closes the latch. A crying red flag closes it at once.
- Poor audio is skipped (not bad, no pressure meanwhile); 10 s of it in a row closes the latch.
- `sudden_calm` is shown and blocks pressure but never closes it; `no_response` is only recorded and changes nothing (decided 12 Dec; `LOCKING_STATES`, `LOCKING_FLAGS`). `frontend/src/lib/guard.ts` is the same latch; `tests/test_latch_sync.py` holds them together.
- Once closed, only `hand off to a human` is possible until the call ends. Nothing reopens it.
- Pressure needs 3 calm readings in a row, each at 0.7 or more.
- A requested handoff, or any error inside the guard, closes it.

Red flags are `crying`, `sudden_calm` and `no_response`. The live pipeline raises all three; crying hands off through the crying add-on (adult crying, 2 speaking seconds in a row) (`lucent/cry_addon.py`, needs `models/cry_addon/`; the plain tagger cut `CRY_CUT` stays `None`). A sigh or heavy breathing with distress already at 35% or more reads that second as distressed (13 Dec, `SOUND_HELP_MIN`). `no_response` needs the caller to say a question was asked (`Call.asked()`), which the Dev and Talk pages do.

A call started for a **vulnerable** borrower (`CallGuard(vulnerable=True)`) never allows a pressure action.

Proof: unit and property tests (`tests/test_latch.py`) and a fuzz test (100,000 calls up to 3 hours, 31.7 million readings, 0 rule breaks). Five deliberately broken latches were all caught. `tests/test_latch_proof.py` (13 Dec) also walks every reachable latch state against every kind of input, so these rules hold for calls of any length.

## Call desk (`frontend/`)

Next.js (App Router), TypeScript, Tailwind, Zustand. Desktop only (1220 px or wider).

| Route | Screen |
|---|---|
| `/console` (`/` redirects) | Live console: call list, transcript or turn timeline, state, actions, handoff |
| `/home` | Shift overview with an escalation bar (scaled distressed probability) |
| `/tickets` | Promises to pay |
| `/account/[borrowerId]` | Borrower: loans, history, vulnerability flag, consent |

Two data sources share one record shape and the same components:

- **Replay:** scripted calls (fictional borrowers), run through `src/lib/guard.ts`, a copy of the latch. Started with **Start scripted calls**.
- **Live line:** one real call from the backend, which the browser reaches through `/api/lucent`. If the connection drops mid-call, the call is handed to a person. It has no transcript.

Scripted only, not detected by any model: the collector tone flag, transcripts and the matched pair. Commitment credibility is a points checklist on live promises (`lucent/credibility.py`); the sample Promises page still shows "not attempted". State is in memory, so a reload resets it. Every widget is described in [FEATURES.md](FEATURES.md). Before a file-mode demo, name the dataset in `AUDIO_CREDIT` (`src/config.ts`).

## Talking with Ava

The browser streams the microphone to a call on the API. After the borrower has been quiet for a second, it asks for a reply:

```
audio → Call (model, rules, latch)  →  state, allowed actions, locked
      → Sarvam → words → label      →  dialog.py  →  the move  →  agent.py (Sarvam words it)  →  Sarvam speaks
```

**Words never reach the safety path.** The text goes only to `dialog.py`; `tests/test_api.py` checks that the records are the same with recognition on and off. `dialog.py` can only pick a pressure line if the latch's `allowed` list holds it. A request for a person, or to stop calling, hands off for the rest of the call. A phone line could feed the same endpoints later.

**The language model only words the move (12 Dec).** It is told the move, how the voice sounds, the ladder's action and the last 8 lines of the call. The opening (consent notice) and the handoff are always fixed lines. Its sentence is checked for threats and for urgency outside the push move; a failing sentence, or any error, gives the fixed line. The check is a word list, so it catches plain cases, not every one: the latch's guarantee covers which move is made, not every word the model writes. Without a key, or with `python -m api --offline`, the server uses local Whisper and the fixed lines. With Sarvam on, the borrower's audio and words leave the machine.

## Server contract

Errors are `{"error": "..."}`. Requests are logged with their time. The browser goes through `/api/lucent`.

| Endpoint | Does |
|---|---|
| `GET /health` | Engine, device, tagger, recognizer |
| `POST /calls?vulnerable=&pushy=` | New call with its own latch; returns `id` |
| `POST /calls/{id}/audio` | Raw 16 kHz float32 → one record per new second, each with a `trace` |
| `POST /calls/{id}/asked` | A question was asked: silence counts from here |
| `POST /calls/{id}/mode` `{"pressure": bool}` | "Pressure more" or "calm down". The latch still decides |
| `POST /calls/{id}/reply?lang=hi\|en` | Ava's next line, or `line: null` |
| `POST /calls/{id}/stop` | End the call |
| `GET /events`, `POST /start`, `POST /stop` | The desk's live line (server-sent events) |
| `GET`, `POST /audio` | The live line's file; POST sends a new one. Restricted datasets are refused by name |
| `POST /collector/tone` | A collector clip → "pressuring" if 2 or more seconds sound angry. Advisory |
| `GET`, `POST /promises` | Promises to pay, kept in `data/promises.json` |

Event messages: `start {m, device, engine}`, `second`, `turn`, `end {saved}`, `error {message}`.

A `second` record has `t`, `speech`, `latched`, and when speaking `p` (raw calm, angry, distressed), `arousal` and `valence` (−1 to +1, null with the emotion2vec+ engines), `reading`, `brief` (state with the rules applied), `action`, `allowed`, `reason` and `ms`. The types are in `frontend/src/types/desk.ts`.

What is not built: [DELIVERABLES.md](DELIVERABLES.md#features-not-built-yet).

**Calls and tickets (13 Dec).** `lucent/store.py` writes to Postgres (`compose.yaml`, `backend/db/`) when it is running at start; without it calls work and nothing is saved. How a call ends is described in [HOW_IT_WORKS.md](HOW_IT_WORKS.md).
