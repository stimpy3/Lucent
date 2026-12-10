# JP Mohan AI call desk

Next.js (App Router) + TypeScript + Tailwind CSS + Zustand. All calls, customers and tickets are demo data;
there is no backend yet.

## Run

Needs Node.js 20.9 or newer.

```
npm install
npm run dev        # http://localhost:3000
```

Also: `npm run build`, `npm run typecheck`, `npm run format`.

## Routes

| Route                   | Screen                                   |
| ----------------------- | ---------------------------------------- |
| `/console`              | Live console (`/` redirects here)        |
| `/home`                 | Shift overview                           |
| `/tickets`              | Open follow-ups; filters live in the URL |
| `/account/[customerId]` | Customer account                         |

## Layout

```
src/
  app/          routes, root layout, theme tokens (globals.css)
  components/   one folder per feature; ui/ holds shared primitives, layout/ the header and clock
  store/        Zustand store: calls, tickets, handoff, toast
  lib/          pure logic (call simulation, emotion scoring, formatting)
  data/         demo data
  types/        domain types
  config.ts     brand, signed-in agent, handoff threshold and layout options
```

## Adding a backend

`lib/simulation.ts` fakes the live calls and `components/layout/SimulationClock.tsx` drives it. Replace
those with real call events that update the store, and swap the files in `data/` for API requests.

Desktop only, like the original design (minimum width 1220px).
