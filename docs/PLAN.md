# Plan

Source spec: [SPEC.md](SPEC.md). What the plan delivers: [DELIVERABLES.md](DELIVERABLES.md).

**Status:** approved on 10 Dec. `[x]` = built and checked; "partly" = code written, not run for real. What is left and why: [DELIVERABLES.md](DELIVERABLES.md#features-not-built-yet).

Demo grade: one laptop, basic tests, no database or login. A task is done when its check passes and `python -m pytest tests` (backend) or `npm test` and `npm run typecheck` (frontend) still pass. One commit per task; push to `dev/soumil` at each checkpoint, which updates the pull request.

## Decisions

- **Words never reach the safety path.** Speech recognition is only for what Ava says back. The state, reading and latch keep using sound alone, and a test proves it.
- **The latch controls Ava.** She says a pressure line only when the latch allows it. "Pressure more" is a request that can be refused; "calm down" is always allowed.
- **Fixed lines, no language model.** A small intent matcher picks from the sales lines. A language model can be added behind the same interface later.
- **Recognition:** Whisper small through `transformers` (already installed), on the GPU when there is one. It runs after each turn, outside the 500 ms update budget.
- **The browser holds the microphone** and streams to the API. The container then needs no audio device, and a real phone line can connect to the same socket later.
- **API:** FastAPI and uvicorn replace `http.server`, keeping today's record shape. The old server goes only once the desk and dev page work on the new one.
- **Docker:** backend only, CPU image. Models and data are mounted, never built into the image.
- **Encoder:** emotion2vec+ base with our own GRU first, since it meets the latency target.
- The test split is run once, after the model and thresholds are frozen.

## What this needs from the team

| Need | Blocks | By |
|---|---|---|
| `backend/data/` and `backend/models/` from the machine that trained, or Hugging Face access and the signed datasets | T6–T10, T25–T27 | 11 Dec |
| Docker Desktop with WSL 2 installed (needs admin) | T20 | 12 Dec |
| Download approval: tagger weights (GitHub, about 20 MB), Whisper small (Hugging Face, about 1 GB), emotion2vec+ base is already here | T21, T22 | 11 Dec |
| Sales team's lines | T16 | 13 Dec |
| 2–4 people to record the matched set, with written consent | T17, T26 | 12 Dec |

This laptop has an RTX 2050 (4 GB) and 376 GB free: enough to extract features and train the small GRU.

## Dependencies

```
Track 1 (service, needs no data)          Track 2 (model, needs data)
T11 API ─┬─ T12 middleware ─ T13 upload   T6 encoder ─ T7 features ─ T8 train ─ T9 defaults
         ├─ T14 desk actions ─ T15 latch                                   │
         ├─ T20 Docker                          T26 matched set ─┐         ├─ T25 thresholds
         └─ T21 recognition ─ T23 talk-back ─ T24 talk screen    └─ T10 results ─ T27 reproduce
T22 crying flag                                                                      │
                                   T16 lines, T17 pair, T18 tone ── T19 wording ── T28 report ── T29 video
```

The two tracks touch different files and can run at the same time with two people.

## Phase A: safety and input (done)

- [x] **T1** Vulnerable borrower in the latch
**10 Dec, later:** T2, T4 and T22 were changed again: nothing locks on resigned, sudden calm or silence, bad audio hands off only after 10 s, and crying is off ([HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 6).

- [x] **T2** Resigned closes the latch
- [x] **T3** Bad audio goes to a person
- [x] **T4** Silence and sudden-calm flags
- [x] **T5** Telephone-line step

## Phase B: the service (11–12 Dec)

- [x] **T11 FastAPI server** (M). One session per call.
  - Done when: health, start, stop, event stream, the dev routes and `POST /api/dev/asked` behave as today; two calls do not share a latch.
  - Check: tests with FastAPI's test client; desk and dev page work in the browser.
  - Needs: none. Files: `backend/api/{main,routes,sessions}.py`, `requirements.txt`, `route.ts`, tests.
- [x] **T12 Middleware** (S).
  - Done when: bad input gets one error shape; requests and update times are logged; restricted audio is refused; audio is saved only when asked.
  - Check: one test each. Needs: T11. Files: `backend/api/middleware.py`, `schemas.py`, tests.
- [ ] **T20 Docker** (S). *Partly: files written; Docker is not installed, so never built.*
  - Done when: `docker compose up` starts the API on port 8765 with `models/` mounted, and the desk works against it. The image holds no data or weights.
  - Check: health call and a dev page session against the container; update time recorded.
  - Needs: T11. Files: `backend/Dockerfile`, `.dockerignore`, `compose.yaml`, `docs/README.md`.
- [x] **T22 Crying red flag on** (S).
  - Done when: the tagger runs by default when its weights are there, and crying in 2 speaking seconds in a row locks the call. Without weights the engine says the flag is off.
  - Check: test with a stand-in tagger; try laughter, a cough and normal speech on the mic and write down false locks.
  - Needs: weights download. Files: `pipeline.py`, tests, dev page info, docs.
  - Note: the cut-off was picked on clean clips, not phone audio, and a false flag locks a call.

**Checkpoint B:** desk and dev page run on the API, in Docker too; crying flag tried live. Push.

## Phase C: Ava talks back (12–13 Dec)

- [x] **T21 Speech recognition** (M).
  - Done when: each finished turn returns text in Hindi or English, and update time stays as before.
  - Check: test that the reading and latch are identical with recognition on and off; time 10 turns on this laptop.
  - Needs: T11. Files: `backend/lucent/asr.py`, `api/sessions.py`, tests.
- [x] **T23 Talk-back engine** (M).
  - Done when: from the words, the state and what the latch allows, it picks one line; intents include "I can't pay", "later", "I'll pay on a date", "stop calling", "talk to a person" and silence; a request to speak to a person hands off; "pressure more" is refused on a stressed, vulnerable or locked call.
  - Check: table of cases as tests, plus a property test that no pressure line is ever chosen when not allowed.
  - Needs: T21. Files: `backend/lucent/dialog.py`, `voice_lines.json`, tests.
- [x] **T24 Talk to Ava screen** (M).
  - Done when: you speak, Ava answers aloud, your words and her line appear, and "calm down" and "pressure more" buttons show what the latch did. Her voice is not analysed as yours.
  - Check: a full Hindi and English exchange in the browser.
  - Needs: T23. Files: `frontend/src/app/talk/`, `components/Talk/`, `lib/dev/use-dev-session.ts`, `render_voice.py`.

**Checkpoint C:** a spoken call runs end to end; distress in the voice stops pressure whatever the words say. Push.

## Phase D: model and evidence (11–13 Dec, beside B and C)

- [ ] **T6 Choose the encoder** (S). Done when large, int8 large and base are timed on this laptop and one under 500 ms is picked. Needs: data and weights.
- [ ] **T7 Training features cut like live** (M). Done when the same audio gives the same features offline and live, telephone step included. Check: 10 validation clips. Files: `extract_e2v.py`, `pipeline.py`. Needs: T6. *Partly: `extract_e2v.py --live` written and tested on made-up audio; needs the data.*
- [ ] **T8 Retrain** (M). Done when the model has a sentence-ID adversarial head and is chosen by false handoffs at 95% distress recall, with `m` set by a rule written first. Check: validation numbers saved in `results/`. Needs: T7.
- [ ] **T9 Default model and states per turn** (S). Done when a start with no flags loads the new model and its `m`, and turn states use all five states. Needs: T8, T11.
- [ ] **T25 Tune the rule thresholds** (M). Done when stressed, resigned, sudden-calm, silence, bad-audio and crying values are set on validation calls, and false handoffs are re-measured with every rule on. Needs: T8, T22.
- [ ] **T26 Matched-text set** (M, partly human work). Done when 2–4 people have recorded the same sentences in different states (Indian English and Hindi), two others have labelled them, and agreement (Krippendorff's alpha) is computed. Consent forms kept outside git. Needs: volunteers.
- [ ] **T10 Results table** (M). Done when `scripts/evaluate.py` writes one row per metric: CCC, UAR, recall at 5% false alarms, matched-text against a text-only model, word probe, gender, age band, region or language, clean against 20 and 10 dB noise, Svarah false alarms, latency. Baselines: eGeMAPS, text-only, no adversarial head. Skipped rows read "not attempted". Test split run once. Needs: T9, T25, T26. *Partly: `scripts/evaluate.py` written and tested on made-up clips; needs the data.*
- [ ] **T27 Reproduce every number** (S). Done when one documented command per number regenerates it from a clean clone with the data. Needs: T10.

**Checkpoint D (13 Dec):** model and thresholds frozen, results table written. Push.

## Phase E: demo and submission (13–14 Dec)

- [x] **T13 Upload a file from the desk** (S). Needs: T12.
- [ ] **T14 Desk actions and promises on the server** (M). Hand-back on a locked call is refused. Needs: T12. *Partly: promises are kept on the backend; desk actions still live in the browser.*
- [ ] **T15 One latch** (M). Scripted calls run on the backend and `guard.ts` is deleted; scripted calls behave as before. Needs: T14.
- [ ] **T16 Sales lines** (S). The placeholders are replaced and rendered. Needs: the lines.
- [ ] **T17 Matched pair live** (S). Two team recordings of the same words run through the model from the desk. Needs: T26 recordings.
- [x] **T18 Collector tone** (S). An angry collector recording raises the flag.
- [ ] **T19 Wording** (S). Ethics panel, README, FEATURES and ARCHITECTURE describe the final system; consent line shown on the talk screen. *Partly: docs describe what exists.*
- [ ] **T28 Technical report** (M). 6 pages at most. Needs: T10.
- [ ] **T29 Video, slides and rehearsal** (M, human work). One offline run of the demo story in [DEMO.md](DEMO.md), a 3-minute video, slides. Needs: T19.

**Checkpoint E:** everything in the Submissions table of [DELIVERABLES.md](DELIVERABLES.md) exists.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Data and weights do not arrive | No retraining, test run or results; 45% of the score depends on them | Settle on 11 Dec. Fallback: download the public sets and train without BhavVani and Basis, and say so |
| Too much for four days | Half-built features on stage | Cut in this order: T18, T13, T15, T14, T24 polish. Never cut T10, T28, T29 |
| Recognition makes the demo look transcript-based | Loses the point of Problem 1 | The words-never-reach-the-latch test, shown on screen and in the report |
| Crying or new rules raise false handoffs | Headline number worsens | T25 measures with them on; switch a rule off if it cannot meet the target |
| Whisper too slow or weak on Hindi | Ava answers late or wrongly | Time it in T21; fall back to Whisper base, and to "sorry, could you say that again" |
| Docker or WSL will not install | No container on this laptop | Run the API directly; Docker is not required by the brief |
