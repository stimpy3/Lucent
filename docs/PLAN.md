# Plan

Source spec: [SPEC.md](SPEC.md)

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

- [x] **T1 Vulnerable borrower in the latch** (row 2, S). Done when a vulnerable call can never get a pressure action. Check: unit test and `fuzz_latch.py`. Files: `latch.py`, `pipeline.py`, their tests.
- [x] **T2 Resigned closes the latch** (row 1, S). Done when two resigned readings in three lock the call. Check: unit test with made-up readings. Files: `brief_states.py`, `pipeline.py`, tests.
- [x] **T3 Bad audio goes to a person** (row 5, S). Done when clipped or dropped-out audio is reported as poor. Check: test with a clipped and a broken signal. Files: `pipeline.py`, tests, dev page reading stage.
- [x] **T4 Silence and sudden-calm flags** (row 4, M). Done when 8 s of silence after a question, or anger followed at once by flat calm, raises a flag. Check: one test each. Crying stays off without the tagger weights. Needs T3.
- [x] **T5 Telephone-line step** (row 7, S). Done when mic and file audio pass through 300–3400 Hz and 8 kHz µ-law. Check: test that a 6 kHz tone is removed; dev page stage 2 shows it. Files: `pipeline.py`, `phone_sim.py`, `DevPage.tsx`.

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

- [ ] **T16 Ava speaks** (row 21, S). Done when each sales line plays from a pre-made file and the borrower's analysis pauses while it plays, so Ava's voice is never read as the borrower. Voice chosen (Kokoro-82M) and working on the dev page with placeholder lines; waits for the sales lines.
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

