# Capability map: collections call desk, V1

Status: map approved 10 Dec 2026. Module specs await review.

## Objective

Turn the bank support desk into a debt-collections desk that satisfies Perfios Problem 1 in the interface:
the borrower's state is read from voice, distress forces a human handoff that nothing can undo, and the
demo shows the affect track, alerts and recommended action updating live.

**User:** a collections specialist who watches bot calls and takes over. **Second audience:** the judges.

**Source of truth:** the problem statement, then the backend's behaviour (`../../Lucent/lucent/pipeline.py`,
`lucent/latch.py`, `scripts/lucent_demo.py`) for data shapes and rules.

## Modules

| Module id | Responsibility | Depends on |
|---|---|---|
| `call-contract` | States, per-second records, turns, actions, data sources | none |
| `safety-handoff` | Distress latch, greyed-out pressure, handoff that cannot be undone | `call-contract` |
| `live-console` | Affect track, state per turn, audio, matched pair, latency, network graphic | `call-contract`, `safety-handoff` |
| `collections-domain` | Borrowers, loans, promises-to-pay; Home, Tickets, Account | `call-contract` |
| `demo-extras` | Collector tone flag, ethics and fairness note | `live-console` |

Build order: `call-contract` → `safety-handoff` → `live-console` → `collections-domain` → `demo-extras`

## Decisions already made

| Question | Decision |
|---|---|
| Data source | Live from the backend demo server, plus scripted replay calls in the same data shape |
| Not yet in the backend (stressed, resigned, red flags, collector tone) | Show them, driven by replay calls, labelled "scripted" |
| Commitment-credibility score | Shown as "not attempted". No number is invented |
| Network graphic | Kept, relabelled |
| Engineering bar | Clean code and clear patterns. No production hardening |

## Assumptions (correct any that are wrong)

1. `C:\CodeBases\frontend` is the only frontend. The older `frontend-vite` port was removed on 10 Dec.
2. The backend is not edited. Anything that needs a backend change is listed as deferred.
3. All sample borrowers are fictional, with Indian names, rupee amounts and Hindi or Indian-English lines.
4. The app keeps its name, "JP Mohan", and its visual design. It stays desktop-only.
5. State stays in memory. No database, login or deployment.

## Shared rules (apply to every module)

### Tech stack
Next.js 16 (App Router), React 19, TypeScript strict, Tailwind CSS 4, Zustand 5. Node 26 is installed.
New dependency proposed: `vitest` (dev only), for the safety rules.

### Commands (run in `frontend/`)
```
npm run dev         # http://localhost:3000
npm run typecheck
npm run build
npm run format
npm test            # vitest run (added by call-contract)
```
Backend for live calls (run in `Lucent/`, with its own venv):
```
python -I scripts/lucent_demo.py --mic --cpu            # microphone
python -I scripts/lucent_demo.py --file call.wav --cpu  # play a file
```

### Project structure (additions)
```
src/lib/guard.ts          latch rules, a mirror of lucent/latch.py (replay calls only)
src/lib/states.ts         the 5 states: label, colour, how each is obtained
src/lib/sources/          live.ts (backend events) and replay.ts (scripted calls)
src/data/replay-calls.ts  scripted per-second records
src/app/api/lucent/       route handlers that forward to localhost:8765
tests/                    vitest
```

### Code style
Pure rules in `lib/`, state changes in the store, components only render. One component per file,
named exports, `@/` imports, Tailwind theme tokens (no raw colour values in components).

```ts
/** Once a call is latched, a later calm reading never reopens it. */
export function applyRecord(call: Call, record: SecondRecord): Call {
  const latched = call.latched || record.latched;
  return {
    ...call,
    latched,
    allowed: latched ? ['hand off to a human'] : record.speech ? record.allowed : call.allowed,
    records: [...call.records, record],
  };
}
```

Names: `PascalCase` components and types, `camelCase` functions, `kebab-case` non-component files.
State and action strings are exactly the backend's, so nothing is translated between them.

### Testing
- Vitest unit tests for `lib/guard.ts` and the record-to-store step. These protect the core promise.
- Everything else: `typecheck`, `build`, and a click-through in the browser against each module's criteria.
- No coverage target and no end-to-end suite.

### Boundaries
- **Always:** run `typecheck` and tests before calling a task done; label scripted data as scripted;
  fail towards handoff when a reading is missing or the connection drops.
- **Ask first:** new dependencies; anything that needs a backend change.
- **Never:** edit the `Lucent` repo; let any path offer a pressure action after a latch; show an invented
  accuracy or credibility number; play dataset audio the demo rules forbid (BhavVani, OMG-Emotion,
  Nonspeech7k, EmoTa).

The folder is not under git. `git init` before the first edit is recommended so changes can be reviewed
and undone.

## Out of scope (deferred)

- Uploading an audio file from the interface: the server takes its file only when it starts.
- Commitment-credibility score and its transcript-only baseline: cut by the team.
- Evaluation dashboard (CCC, UAR, fairness gaps): belongs in the report.
- Post-call summary, feedback loop, Mode B tip cards: not required by the problem statement.
- Mobile layout, login, persistence.

## Risks

- **Time.** The backend plan wants everything built by 11 Dec; finals start 15 Dec. If short, stop after
  `live-console`: the first three modules cover the demo requirements, with domain data swapped in as
  part of the replay calls.
- **Live readings.** The team's own notes say model v1 read a calm person on a laptop mic as distressed.
  The interface shows which engine is running; choosing it is a backend decision.
- **Speed.** The team measured 669 ms per update on CPU with emotion2vec+ large, over the 500 ms target.
  The interface shows the real figure.
