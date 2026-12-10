# Spec: Lucent backend for the finals, V1

Status: **planned, awaiting approval of the plan** (bottom of this file). The dev page (row 20) and a minimum loudness for the voice check were built on 10 Dec.

## Objective

Make the backend deliver, truthfully and live, what the call desk shows and what Problem 1 asks for. The user is a collections specialist; the second audience is the judges. Finals are 15–18 Dec.

Finals scoring: live demo 25%, success metrics 30%, evaluation rigour 15%, responsible design 15%, presentation and documentation 15%.

## Assumptions (correct any that are wrong)

1. The call desk's features are the feature set. The only new screen is the dev page.
2. The overall approach stays: voice → encoder → small GRU with memory → rules → latch. It is sound; the faults are in how it is fed, wired and measured.
3. Datasets, features and model weights exist on a GPU machine. This checkout has none (`backend/data/` holds only a run log).
4. Demo grade: one machine, one user, state in memory, no login, no database.
5. Commitment credibility stays "not attempted". The collector tone flag stays scripted unless P2 time remains.

## Is the approach correct?

| Layer | Verdict |
|---|---|
| Voice-only encoder + GRU with memory | Correct. Memory halved false handoffs |
| Latch as the single gate in code | Correct, and the strongest part. Gaps in what feeds it |
| Live feature pipeline | **Wrong in one way:** the model trains on whole clips but runs on 3 s windows |
| Rule states and red flags | **Incomplete:** shown on screen, but cannot trigger protection live |
| Evaluation | **Incomplete:** three Minimum Viable items are missing |
| Serving | Too thin for the desk: one global run, file fixed at start |

## Current and suggested system

P0 = Minimum Viable or a safety rule. P1 = scores marks. P2 = only if time remains.

| # | Area | Current system | Suggested system | Improvement | P |
|---|---|---|---|---|---|
| 1 | Resigned borrower | Rule shown on screen only; the live latch ignores it | Resigned closes the latch, with thresholds set on validation | Meets "no escalation once vulnerability is detected" on the live line | P0 |
| 2 | Vulnerable borrower | "No pressure" is enforced only in the browser | `CallGuard` takes a vulnerable flag and never allows pressure | The ethics guarantee is in one place, in code | P0 |
| 3 | Two latches | `latch.py` plus a copy in `guard.ts` for scripted calls | Scripted calls run on the backend through the real latch; delete the copy | One thing to prove; the demo shows the real gate | P1 |
| 4 | Red flags | Crying switched off; no-response and sudden-calm not built, though the desk shows sudden calm | Build the two rules; turn crying on after a phone-audio check | Quiet or silent distress is not missed; screen matches system | P1 |
| 5 | Bad audio | The latch accepts "poor audio" but the pipeline never reports it | Flag clipping, dropouts and near-silent input | Degraded audio fails towards a person | P1 |
| 6 | Train and live mismatch | Features trained from whole clips; live uses 3 s windows. Measured on v1: 32.6% false live, 22.2% offline | Extract training features exactly as live does, then retrain | Likely fewer false handoffs; offline numbers describe the demo | P0 |
| 7 | Telephone audio | Training uses phone-band copies; mic and file input go in as clean 16 kHz | Pass live input through the same 300–3400 Hz, 8 kHz codec step | Brief requires telephone audio; same domain as training | P0 |
| 8 | CPU latency | 702 ms per update (target 500) | Measure in order: int8 quantisation, 2 s window, smaller encoder. Pick **before** retraining | Meets a listed metric on the laptop | P0 |
| 9 | Defaults | Server defaults to v1, which reads calm live voices as distressed; `m` is typed by hand | Default to the chosen engine; store `m` and thresholds with the model | A wrong flag cannot ruin the demo | P0 |
| 10 | Model selection | Best round picked by per-second UAR; `m` chosen partly by looking at results | Pick by false handoffs at ≥ 95% distress recall; fix `m` by a rule written first; softer class weights | Optimises the goal; a defensible number | P1 |
| 11 | Content invariance | Adversarial head dropped; matched-text and text-only tests not run | Sentence-ID gradient-reversal head; run matched-text test against a text-only baseline | Named in the brief and Minimum Viable | P0 |
| 12 | Held-out results | Test split never run; no CCC for the current model; no fairness table | One evaluation script, run once after freezing: CCC, UAR, recall at stated false-alarm rate, gender, age band, region or language, noise, latency | Covers every success metric (30% + 15%) | P0 |
| 13 | State per turn | Argmax of the three model states | Turn state uses all five states | "Discrete state per turn" matches what is shown | P1 |
| 14 | Matched pair | Scripted takes in the desk | Real CC BY audio pair run live from the desk | Required demo item, done with the real model | P0 |
| 15 | Server | `http.server`, one global run, audio file chosen on the command line | FastAPI: sessions per call, upload or pick audio, stream events | File input from the desk; calls do not collide | P1 |
| 16 | Middleware | None | Localhost-only CORS, input validation, request and latency log, one error shape, restricted-audio refusal | Bad input fails safely and visibly | P1 |
| 17 | Desk actions | Take, hand back and promises live in the browser | Backend endpoints; hand-back refused on a latched call | The rule holds whatever the client does | P1 |
| 18 | Privacy | Mic runs save audio by default | Save audio only when asked | DPDP-friendly default | P1 |
| 19 | Collector tone | Scripted | Run the same model on the collector's audio; anger flags it | Turns a stretch goal from mock to real | P2 |
| 20 | Seeing inside (**built**) | The model is a black box on screen | `/dev` page: browser mic through every stage, each with an "i" description | Shows where a wrong reading starts | P1 |
| 21 | Agent's voice | None: "Ava" exists only as text in scripted calls | Sales lines turned into audio files once, played from the desk | The demo can be heard, with no model running during the call | P2 |

## Dev page

A testing tool, opened by the **Dev** button at the top left. Not part of the specialist's workflow.

Stages in order: waveform, telephone processing (shown as not built), 3 s window, voice check, sound tagger, encoder features, layer mix, projection, GRU memory, emotion outputs, distressed scaling, reading, stressed and resigned rules, action ladder, safety latch, action, turn state, time per update.

- Any past second can be picked from a timeline and inspected.
- A switch makes the simulated bot keep asking for payment, to watch the latch block it.
- It uses the real `Call` code with tracing on, so it cannot differ from the desk. Tracing never changes a decision (tested).
- No audio or results are saved.
- Rows 2, 4, 5 and 7 change stages shown here; each updates its stage when built.

## Modules and build order

| Module id | Responsibility | Rows | Depends on |
|---|---|---|---|
| `pipeline` | Audio in, features, model, states, flags, latch | 1, 2, 4–9, 13 | none |
| `evaluation` | Selection rule, invariance, held-out results | 10–12 | `pipeline` |
| `api` | Server, sessions, middleware, endpoints | 15–18 | `pipeline` (latch interface) |
| `integration` | Desk uses the API; matched pair; final wording | 3, 14, 19 | `api` |
| `devpage` | Stage-by-stage view of the pipeline (built) | 20 | `pipeline` |

Order: `pipeline` → `evaluation` → `api` → `integration`. `api` can start beside `evaluation`.

Inside `pipeline`: latency choice (8), then feature parity and phone audio (6, 7), then retrain, then thresholds (1, 4).

## Success criteria

`pipeline`
1. A resigned reading and a vulnerable borrower each make pressure unreachable; tests and the fuzz test cover both.
2. The same audio gives matching per-second readings offline and live.
3. Median update time under 500 ms on the laptop CPU.
4. Starting the server with no engine flags runs the chosen model with its own `m`.

`evaluation`
1. One command writes the results table, one row per success metric, with baseline; anything skipped reads "not attempted".
2. The test split is run once, after model and thresholds are frozen.
3. On fresh validation calls: at most 12.5% false handoffs at ≥ 95% audible distress recall, or the miss is reported.

`api`
1. A call can be started from mic, uploaded file or scripted scenario, and streamed to the desk.
2. No endpoint can reopen a latch or return a pressure action after it.

`integration`
1. `guard.ts` is gone and the scripted calls behave as before.
2. The matched pair plays real audio through the model.
3. Last step: the Ethics and fairness panel is rewritten to describe the final system (today it wrongly says stressed and resigned appear only in scripted calls).

## API

| Method and path | Does |
|---|---|
| `GET /api/health` | Engine, device, `m` |
| `GET /api/borrowers` | Borrowers and vulnerability |
| `POST /api/calls` | Start: `mic`, `file` or `scenario`; optional borrower |
| `POST /api/audio` | Upload a file for a call |
| `GET /api/calls/{id}/events` | Server-sent events, same record shape as today |
| `POST /api/calls/{id}/stop` | End the call |
| `POST /api/calls/{id}/actions` | Take, hand back, resolve, request a bot action; all through the latch |
| `GET, POST, PATCH /api/promises` | Promises to pay; "needs human" decided here |
| `POST /api/dev/start`, `POST /api/dev/audio` | Dev page (exist today on the demo server without `/api`) |

The browser keeps talking to Next.js, which forwards to the backend.

## Tech stack

Python 3.11, torch, transformers, FunASR (existing); FastAPI and uvicorn (new). Next.js 16, React 19, TypeScript, Zustand (existing).

## Commands

```
backend/   python -m pytest tests
           python -I scripts/fuzz_latch.py
           uvicorn api.main:app --port 8765          (new)
           python -I scripts/evaluate.py             (new)
frontend/  npm run dev | npm test | npm run typecheck | npm run build
```

## Project structure

```
backend/
  lucent/    audio, features, model, rules, latch, session: no web code
  api/       main, routes, middleware, schemas
  scripts/   data preparation, training, evaluate; one-off diagnostics removed or grouped
  tests/
frontend/    unchanged layout; lib/sources talks to /api
docs/
```

## Code style

Small pure functions, typed, no web or file access inside `lucent/` rules. Routes only validate and call.

```python
@router.post("/calls/{call_id}/actions")
def request_action(call_id: str, body: ActionRequest, calls: Calls = Depends(get_calls)) -> Decision:
    """Every request goes through the call's latch; the route decides nothing."""
    return calls.get(call_id).request(body.action)
```

## Testing

pytest for rules, latch (property and fuzz), pipeline with a stand-in model, and API routes with FastAPI's test client. Vitest for the desk. No end-to-end suite; the demo is checked by hand in the browser.

## Boundaries

- **Always:** every action through `CallGuard`; run tests before calling a task done; label scripted data; report missed targets.
- **Ask first:** new dependencies; changing latch numbers; retraining; deleting scripts or saved results.
- **Never:** tune or select on the test split; commit data or weights; play restricted audio; invent a number.

## Out of scope

Commitment-credibility score, feedback loop, post-call summary, authentication, database, deployment, mobile layout, more training data.

## Open questions

1. Where are the datasets and weights, and is a GPU available before 13 Dec? Without them rows 6, 10, 11 and 12 cannot be done.
2. May FastAPI and uvicorn be added?
3. Is the emotion2vec+ licence acceptable to the organisers?
4. If time runs short, is "P0 rows only" the agreed cut?

## Plan

Demo grade: one laptop, basic tests, no new infrastructure. A task is done when its check passes and `python -m pytest tests` (backend) or `npm test` and `npm run typecheck` (frontend) still pass.

### Decisions

- Safety rows go first: they need no data and protect the demo whatever happens to the model.
- The telephone step uses G.711 µ-law, which needs no ffmpeg (not installed here).
- Encoder choice comes before retraining. emotion2vec+ base took 210 ms per update on this laptop as downloaded, so base features with our GRU is the first thing to try against large (702 ms).
- One backend server. FastAPI replaces `http.server` and keeps today's record shape, so the screens barely change.
- The agent only speaks fixed lines: no language model and no speech recognition.

### Dependencies

```
T1–T5 safety and input ─────┐
T6 weights, data, encoder ──┼─ T7 features ─ T8 train ─ T9 defaults ─ T10 results
T11 API ─ T12 middleware ─ T13 upload ─ T14 desk actions ─ T15 one latch
                            └────────── T16 voice, T17 matched pair, T18 tone ─ T19 wording
```

### Phase A: safety and input (10–11 Dec, this laptop)

- [ ] **T1 Vulnerable borrower in the latch** (row 2, S). Done when a vulnerable call can never get a pressure action. Check: unit test and `fuzz_latch.py`. Files: `latch.py`, `pipeline.py`, their tests.
- [ ] **T2 Resigned closes the latch** (row 1, S). Done when two resigned readings in three lock the call. Check: unit test with made-up readings. Files: `brief_states.py`, `pipeline.py`, tests.
- [ ] **T3 Bad audio goes to a person** (row 5, S). Done when clipped or dropped-out audio is reported as poor. Check: test with a clipped and a broken signal. Files: `pipeline.py`, tests, dev page reading stage.
- [ ] **T4 Silence and sudden-calm flags** (row 4, M). Done when 8 s of silence after a question, or anger followed at once by flat calm, raises a flag. Check: one test each. Crying stays off without the tagger weights. Needs T3.
- [ ] **T5 Telephone-line step** (row 7, S). Done when mic and file audio pass through 300–3400 Hz and 8 kHz µ-law. Check: test that a 6 kHz tone is removed; dev page stage 2 shows it. Files: `pipeline.py`, `phone_sim.py`, `DevPage.tsx`.

**Checkpoint A:** tests pass; on the dev page, pressure cannot be reached by a vulnerable or resigned caller.

### Phase B: model (11–13 Dec, needs data, weights and a GPU)

- [ ] **T6 Choose the encoder** (row 8, S). Done when large, int8 large and base are timed on the laptop and one under 500 ms is picked. Needs: datasets and weights in `backend/`.
- [ ] **T7 Training features cut like live** (row 6, M). Done when the same audio gives the same features offline and live. Check: compare 10 validation clips. Files: `extract_e2v.py`, `pipeline.py`. Needs T5, T6.
- [ ] **T8 Retrain** (rows 10, 11, M). Done when the model has a sentence-ID adversarial head and is picked by false handoffs at 95% distress recall, with `m` set by a rule written first. Check: validation numbers saved in `results/`. Needs T7.
- [ ] **T9 Default model and states per turn** (rows 9, 13, S). Done when a start with no engine flags loads the new model and its `m`, and turn states use all five states. Needs T8.
- [ ] **T10 Results table** (rows 11, 12, M). Done when `evaluate.py` writes one row per success metric: CCC, UAR, recall at a false-alarm rate, matched-text against text-only, gender, age band, language, noise, latency. Skipped rows read "not attempted". Test split run once. Needs T9.

**Checkpoint B:** model and thresholds frozen on 13 Dec.

### Phase C: backend API (11–13 Dec, beside phase B)

- [ ] **T11 FastAPI server** (row 15, M). Done when start, stop, events and the two dev routes work as today. Check: tests with FastAPI's test client; desk and dev page work. Files: `api/main.py`, `requirements.txt`, tests, `route.ts`.
- [ ] **T12 Middleware** (rows 16, 18, S). Done when bad input gets one error shape, requests are logged, restricted audio is refused and audio is saved only on request. Check: one test each. Needs T11.
- [ ] **T13 Upload a file from the desk** (row 15, S). Done when a chosen file plays and is analysed. Needs T12.
- [ ] **T14 Desk actions and promises** (row 17, M). Done when take, hand back, resolve and promises go to the backend, and hand-back on a locked call is refused. Needs T12.
- [ ] **T15 One latch** (row 3, M). Done when scripted calls run on the backend and `guard.ts` is deleted. Check: scripted calls behave as before. Needs T14.

**Checkpoint C:** a full call works from the desk, with no safety rule left in the browser alone.

### Phase D: demo (14 Dec)

- [ ] **T16 Ava speaks** (row 21, S). Done when each sales line plays from a pre-made file and the borrower's analysis pauses while it plays, so Ava's voice is never read as the borrower. Needs the lines and a voice choice.
- [ ] **T17 Matched pair** (row 14, S). Done when two team recordings of the same words run through the model from the desk, with consent forms.
- [ ] **T18 Collector tone** (row 19, S, first to cut). Done when an angry collector recording raises the flag.
- [ ] **T19 Wording** (S). Ethics and fairness panel, then README, describe the final system.

**Checkpoint D:** one rehearsal of the demo story in `DEMO.md`, offline, with a backup video.

Team work outside the code: technical report (6 pages at most) and demo video (3 minutes at most).

### Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Data, weights or GPU not available | Phase B cannot run | Settle by 11 Dec; otherwise demo the current model and mark rows "not attempted" |
| Base encoder is less accurate than large | Latency or accuracy target missed | Report both; use int8 large if base loses too much |
| New safety rules raise false handoffs | Headline number worsens | Re-measure at T10; thresholds set on validation only |
| Five days | Not everything fits | Cut T18, then T16, T15 and T14 |

