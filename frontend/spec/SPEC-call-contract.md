# Spec: call-contract, V1

Shared rules, commands and boundaries: [capability-map.md](capability-map.md).

## Objective
One data shape for a call, used by both live and replay calls, so screens never care where data came from.

## States

| State | How it is obtained | Evasive / cooperative |
|---|---|---|
| calm | model | covers "cooperative" |
| angry | model | |
| distressed | model | |
| stressed | rule on arousal and valence against the caller's own start (scripted for now) | covers "evasive" |
| resigned | rule against the caller's own start (scripted for now) | |

The interface shows this mapping, because the problem statement requires merged states to be documented.
Added 10 Dec: the Home list has an escalation bar again. It is the model's scaled distressed probability, not
the old made-up index.

Remove: `anger`, `frustration`, `anxiety`, `confusion`, the "escalation index" and its 0.75 threshold.

## Actions
`continue`, `slow down and empathise`, `offer restructuring`, `hand off to a human`,
and the two pressure actions `push for payment today`, `warn about consequences`.

## Records (as the backend sends them)

```ts
type ModelState = 'calm' | 'angry' | 'distressed';
type State = ModelState | 'stressed' | 'resigned';

interface Turn { start: number; end: number; state: State; confidence: number }

type SecondRecord =
  | { t: number; speech: false; action: null; latched: boolean; turn?: Turn }
  | {
      t: number; speech: true;
      p: [number, number, number];          // calm, angry, distressed, before scaling
      arousal: number | null;               // -1..1; null with the emotion2vec+ engine
      valence: number | null;
      reading: { state: State; confidence: number; audio_ok: boolean; red_flag?: RedFlag };
      action: Action; allowed: Action[]; latched: boolean; reason: string;
      ms: number;
      turn?: Turn;
    };
```

Server messages: `start {m, device, engine}`, `second`, `turn`, `end {saved}`, `error {message}`.
`red_flag` is `crying`, `sudden_calm` or `no_response`.

## Data sources
- **Live:** route handlers forward `GET /events`, `GET /audio`, `POST /start`, `POST /stop` to
  `127.0.0.1:8765`, so the browser stays on one origin. Events must reach the page within 1 s (not buffered).
- **Replay:** scripted records, one per second, run through `lib/guard.ts` so latch behaviour is real
  even though readings are scripted.
- The live call appears in the call list as one extra entry, "Live line". With the server off, it shows
  "Backend not running" and replay calls still work.
- Live calls have no transcript (the backend is voice-only). Replay transcripts are marked
  "for the agent only, never an input to the state".

## Success criteria
1. No reference to the old five emotions or the escalation index remains.
2. A replay call and a live call render through the same components.
3. `lib/guard.ts` gives the same decision as `lucent/latch.py` on these cases: 2 bad of 3 latches;
   a red flag latches at once; a missing, low-confidence or poor-audio reading counts as bad; pressure is
   allowed only after 3 calm readings at 0.7 or more; nothing unlatches.
4. Readings with `arousal: null` render without errors.
