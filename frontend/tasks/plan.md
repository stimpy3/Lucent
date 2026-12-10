# Implementation plan: collections call desk, V1

Source spec: [spec/capability-map.md](../spec/capability-map.md) and its five module specs.
Task list: [todo.md](todo.md).

## Overview
Turn the Next.js support desk into a collections desk that meets Problem 1 in the interface: five states,
arousal and valence, a handoff nothing can undo, live data from the backend with scripted replay calls
beside it, and borrower and promise-to-pay screens. `frontend/` is the only frontend.

## Architecture decisions

- **Add beside, then remove.** The old `calls` shape is read by every screen. The new `deskCalls` slice is
  added next to it, screens move one at a time, and the old code is deleted in task 21. The app builds
  after every task. Until task 19, Home and Borrower still show the old calls.
- **One record shape.** Live and replay both produce `SecondRecord`; one pure function, `applyRecord`,
  turns a record into call state. Screens never know the source.
- **The latch lives in `lib/`.** Replay calls go through `lib/guard.ts`. Live calls trust the backend's
  `latched` and `allowed`. In both, the UI never lets a latch go back to false.
- **Browser talks only to Next.** Route handlers under `app/api/lucent/` forward to `127.0.0.1:8765`.
  Read the route-handler guide in `node_modules/next/dist` first, as `AGENTS.md` asks.
- **No chart library.** One small SVG `LineChart` covers both charts.

## UI consistency rules (every task)

1. Build from `components/ui/`: `Card`, `CardHeader`, `CardBody`, `CardAction`, `Button`/`buttonClasses`,
   `Tag`, `Avatar`, `Icon`, `Meter`, `Modal`, `SegmentedControl`, `StatTile`, `EmptyState`, `Toast`.
2. A pattern used twice becomes a shared component in `ui/`. Do not copy class strings between features.
3. Colours, sizes and radii come from the tokens in `app/globals.css`. No hex values in components.
4. Keep the existing layouts: three-column console, 12-column Home and Borrower grids, URL-held filters.
5. Feature folders under `components/`, one component per file, named exports.

### New shared components

| Component | Why | Used by |
|---|---|---|
| `ui/StateTag` | one label and colour per state, with a "scripted" or "rule" mark | call list, transcript, Home, Promises, Borrower |
| `ui/Banner` | the console's two hand-built notice bars, plus the latch banner | console, Borrower |
| `ui/LineChart` | affect track and state probabilities | console |
| `ui/Chip` | `CHIP` is defined twice today | Borrower header, console borrower card |
| `ui/FieldList` | label and value rows are built twice today | Promise detail, Borrower profile, ethics note |

## Dependency graph

```
types + states ── guard ── replay data ── store slice
                                             ├── call list, transcript
                                             ├── actions + latch banner ── handoff ── assist panel
                                             ├── state card, charts, turns, network
                                             ├── live source ── live controls
                                             ├── matched pair
                                             └── promises ── Promises ── Borrower ── Home ── cleanup
                                                                                  └── extras
```

## Verification
After every task: `npm run typecheck`, `npm test` (from task 2), and a look at the changed screen in the
browser. At each checkpoint also `npm run build`, with the dev server stopped.

## Time
Finals start 15 Dec; the team's build target is 11 Dec. Checkpoint C (task 15) covers the demo
requirements and is the stopping point if time runs out. Tasks 1 to 15 carry the safety and demo work;
16 to 23 carry the domain screens and extras.

If stopped at C, still do the "Short route" in [todo.md](todo.md): without it the old support-desk screens
remain next to the new console.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Next buffers the forwarded event stream | High | Task 13 checks event timing first; set no-transform headers, and if needed connect directly and ask for a backend CORS header |
| `lib/guard.ts` drifts from `latch.py` | High | Tests named after the backend's rules (task 2) |
| Backend server not set up on this laptop (venv, model) | Medium | Task 13 can be checked against recorded events; confirm setup before task 14 |
| Two call lists during the transition confuse a demo | Medium | Do not demo between tasks 5 and 19 without saying so |
| Live model reads a calm speaker as distressed | Medium | Engine name is on screen; engine choice belongs to the backend team |

## Open questions
- Is the backend environment (`Lucent/.venv` and model download) set up on this machine? Needed for task 14.
- Which dataset audio will be played, so the credit line names it?
