# JP Mohan AI call desk

Next.js (App Router) + TypeScript + Tailwind CSS + Zustand. The console shows scripted calls, plus one live line fed by the Lucent
backend. Customers and tickets are demo data.

## Run

Needs Node.js 20.9 or newer.

```
npm install
npm run dev        # http://localhost:3000
```

Also: `npm test`, `npm run build`, `npm run typecheck`, `npm run format`.

## Live line

Run the backend from the `Lucent` repo (its README says how to install it):

```
python -I scripts/lucent_demo.py --mic --cpu --engine e2v-large
python -I scripts/lucent_demo.py --file call.wav --cpu --engine e2v-large
```

Then open `/console`, pick **Live line** and press **Start**. The app reaches the backend at
`127.0.0.1:8765` through `/api/lucent`. If the connection drops during a call, the call is handed to a
person. Before a demo in file mode, name the dataset in `AUDIO_CREDIT` (`src/config.ts`).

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
  store/        Zustand stores: desk calls (console), tickets and the older screens
  lib/          pure logic (latch, live and replay sources, formatting)
  data/         demo data
  types/        domain types
  config.ts     brand, signed-in agent, handoff threshold and layout options
```

## Still to move over

Home, tickets and account pages still read the older made-up calls in `lib/simulation.ts`.

Desktop only, like the original design (minimum width 1220px).
