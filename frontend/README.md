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

Run the backend from the repository root (the [root README](../README.md) says how to install it and get
the model):

```
python -I scripts/lucent_demo.py --mic --engine e2v-gru --m 0.4
python -I scripts/lucent_demo.py --file call.wav --engine e2v-gru --m 0.4
```

Without access to our model, use the public one: `--engine e2v-large --m 0.013`.

Then open `/console`, pick **Live line** and press **Start**. The app reaches the backend at
`127.0.0.1:8765` through `/api/lucent`. If the connection drops during a call, the call is handed to a
person. Before a demo in file mode, name the dataset in `AUDIO_CREDIT` (`src/config.ts`).

## Routes

| Route                   | Screen                                   |
| ----------------------- | ---------------------------------------- |
| `/console`              | Live console (`/` redirects here)        |
| `/home`                 | Shift overview                           |
| `/tickets`              | Promises to pay; filters live in the URL |
| `/account/[borrowerId]` | Borrower                                 |

## Layout

```
src/
  app/          routes, root layout, theme tokens (globals.css), the backend proxy
  components/   one folder per feature; ui/ holds shared primitives, layout/ the header and clock
  store/        desk-store (calls), app-store (promises, toast)
  lib/          pure logic (latch, live and replay sources, promises, formatting)
  data/         fictional demo data
  types/        domain types
  config.ts     brand, signed-in agent, audio credit
```

Borrowers, calls and promises are fictional and held in memory, so a reload resets them.

The scripted calls wait for **Start scripted calls** on the console.

Desktop only, like the original design (minimum width 1220px).
