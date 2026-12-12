# Tasks: Lucent minimal demo

Plan: [plan.md](plan.md). Spec: [docs/SPEC-demo.md](../docs/SPEC-demo.md).

Sizes: S = 1–2 files, M = 3–5. Deleted files are not counted. "Checks pass" means `python -m pytest tests` in `backend/`, and `npm run typecheck` and `npm run build` in `frontend/`.

## Phase A: ready

- [ ] **1. Set up the Mac** (S, needs: you)
  - Install Python 3.11, Node and the backend and frontend packages. Start Docker and Ollama, pull `qwen2.5:1.5b`, download Whisper and the GRU weights.
  - Done when: `docker ps`, `ollama list` and `node -v` work, and the tests on the branch pass as they are.
  - Check: run the commands above. Note any package that needed a different version on a Mac.
  - Files: `backend/requirements.txt`, only if a version must change
  - Status 13 Dec: all done except starting Docker Desktop once (not needed until task 13). No package version had to change. 83 backend and 60 frontend tests pass.

- [ ] **2. Check the emotion model keeps up** (S, needs: 1)
  - Run the existing Dev page with the GRU engine while Ollama has its model loaded. Try two or three voices.
  - Done when: the time per update is written in `docs/HOW_IT_WORKS.md` section 14, and the engine is chosen. It must stay under 1 s to keep up; the brief's target is 500 ms.
  - Check: two minutes of talking on Dev with no growing backlog.
  - Files: `docs/HOW_IT_WORKS.md`
  - Status 13 Dec: speed measured, voices not tried yet. GRU engine with Ollama loaded, 21 updates on a made-up test sound: median 131 ms on the CPU, 60 ms on the Mac's GPU, same output. Not measured together with the browser, Whisper and Postgres.

**Checkpoint A:** you confirm the engine.

## Phase B: small

- [x] **3. Cut the frontend to Dev and Talk** (M, needs: nothing)
  - Delete home, console, promises, account, scripted calls, `guard.ts`, stores, the agent-voice panel and the frontend tests. Add a plain top bar. Remove `zustand` and `vitest`.
  - Done when: only `/dev` and `/talk` remain, with no unused components. `test_latch_sync.py` is deleted with `guard.ts`.
  - Check: checks pass; both pages open with no console errors.
  - Files: `app/layout.tsx`, `layout/TopBar.tsx`, `Dev/DevPage.tsx`, `types/desk.ts`, `package.json`
  - Status 13 Dec: done. Talk still shows its old controls and cannot speak, because its recorded lines are missing here; task 4 replaces it. The live readings on Dev were checked through the API with a synthetic voice, not with a microphone.

- [x] **4. Talk to the Ollama model** (M, needs: 1, 3)
  - `llm.py` holds one `reply(history, tone=None)`. `POST /talk` takes audio and history, and returns the words heard and the reply. The page is tap to speak, tap to send, and the browser speaks the answer.
  - Done when: a spoken English sentence gets a spoken reply, and the page says so plainly if Ollama is not running.
  - Check: a three-turn conversation by hand; one test of `/talk` with stand-ins.
  - Files: `lucent/llm.py`, `api/app.py`, `Talk/TalkPage.tsx`, `lib/speak.ts`, `tests/test_api.py`
  - Status 13 Dec: done. Checked in the browser with the Mac's own voice as the microphone, not a person. Replies take about 1 s once the model is loaded, 3.6 s the first time. The model still asks for "details" at times.

- [x] **5. Move the model code out of `scripts/`** (M, needs: nothing)
  - `lucent/model.py` gets only what a live call uses: the GRU, its loader, emotion2vec+ features and the phone-line filter.
  - Done when: nothing in `lucent/` or `api/` imports from `scripts/`, and the GRU gives the same output as before on one fixed clip.
  - Check: tests pass; compare the outputs before and after. Without the weights, compare on random weights.
  - Files: `lucent/model.py`, `lucent/pipeline.py`, `api/app.py`, `tests/test_pipeline.py`
  - Status 13 Dec: done. Both engines give exactly the same output as before on a fixed synthetic clip.

- [x] **6. Cut the backend** (M, needs: 4, 5)
  - Delete `scripts/`, `results/`, `live.py`, `dialog.py`, `simcalls.py`, `metrics.py`, `voice_lines.json`, the Docker image files, their tests, and the WavLM and clip engines. Drop their endpoints and packages. The GRU engine becomes the default.
  - Done when: the remaining endpoints are health, talk, and the call ones Dev uses; `python -m api` starts with no flags.
  - Check: checks pass; Dev and Talk still work.
  - Files: `api/app.py`, `api/sessions.py`, `api/__main__.py`, `lucent/pipeline.py`, `requirements.txt`
  - Status 13 Dec: done. Removed with `/reply`: the tests that words never reach the safety path and that a locked call is handed off. Tasks 11 and 12 bring both back. The first update of a run takes over 1 s (cold model); warm it up at startup in task 11.

**Checkpoint B:** Talk and Dev both work by hand. You see the smaller codebase.

## Phase C: decide

- [x] **7. Matrix rules** (M, needs: 6)
  - `matrix.py` holds the spec's tone and handoff rows and `tone_for()`. Each call record gains its tone. `GET /matrix` returns the rows and `POST /matrix/run` runs a list of states through the real ladder and latch.
  - Done when: every row gives the tone in the spec, "distressed, distressed" returns a locked handoff, and nothing after it unlocks.
  - Check: one test per row.
  - Files: `lucent/matrix.py`, `lucent/pipeline.py`, `api/app.py`, `tests/test_matrix.py`
  - Status 13 Dec: done. Added a row the spec missed: one distressed or unsure second. Readings, actions and locks are unchanged on a fixed synthetic clip.

- [x] **8. Matrix screen** (S, needs: 3, 7)
  - The table from `GET /matrix`, and a strip of state buttons that shows the tone, action and lock for each second.
  - Done when: clicking angry for 20 s reaches "offer restructuring", and two distressed seconds show the lock. Crying is marked off when its files are missing.
  - Check: by hand in the browser.
  - Files: `app/matrix/page.tsx`, `Matrix/MatrixPage.tsx`, `layout/TopBar.tsx`
  - Status 13 Dec: done. The button and lost-connection handoff is marked "not built yet"; task 12 turns it on (`rows()` in `matrix.py`).

- [x] **9. Five scores** (M, needs: 6)
  - The stressed and resigned rules also return a strength from 0 to 1, where 0.5 is where they fire. Records carry all five scores, and Dev shows them.
  - Done when: no state or handoff changes, and the two rule scores are marked "rule".
  - Check: a test that 0.5 and the rule firing agree; existing tests unchanged.
  - Files: `lucent/brief_states.py`, `lucent/pipeline.py`, `ScoreBars.tsx`, `Dev/DevPage.tsx`, `tests/test_brief_states.py`
  - Status 13 Dec: done. On Dev, a 28 s computer voice that should sound neutral read as angry for many seconds, up to 0.94, and a quiet, flat ending read as angry, not resigned. Check with real voices before the live call is judged.

**Checkpoint C:** you try the Matrix screen and correct any row.

## Phase D: live call

- [x] **10. Chats page** (S, needs: 3, 9)
  - The homepage: three chats, two fixed samples, and a third with **Start talking live** (not wired yet).
  - Done when: both samples open, are labelled "sample", and one of them ends in a handoff.
  - Check: by hand.
  - Files: `app/page.tsx`, `Chats/ChatsPage.tsx`, `Chats/samples.ts`, `layout/TopBar.tsx`
  - Status 13 Dec: done. The **Start talking live** button is shown but disabled until task 11.

- [x] **11. Live call with tone** (M, needs: 4, 7, 9, 10)
  - The button starts a call. The agent greets, listens, and replies after one quiet second using the current tone and speed. The side panel shows scores, arousal and valence, tone, action and reason.
  - Done when: a tense voice makes the next reply slower and softer, and the records are the same with speech recognition on or off.
  - Check: a one-minute call by hand; the recognition test.
  - Files: `api/app.py`, `api/sessions.py`, `Chats/LiveCall.tsx`, `lib/dev/use-dev-session.ts`, `tests/test_api.py`
  - Status 13 Dec: done. Ran in the browser with a computer voice: tone and speed change, and Ava starts to answer 1 to 2 s after the pause. Ava checks in once after 8 silent seconds. The small model does not always show the tone in its words; speed always changes.

- [x] **12. Handoff** (M, needs: 11)
  - On a lock, the **Talk to a person** button, or a lost connection: speech stops, the fixed handoff line plays, and the chat shows the time and reason.
  - Done when: after any of the three the agent never replies again, and a test shows the model is not called.
  - Check: trigger all three by hand.
  - Files: `api/app.py`, `api/sessions.py`, `Chats/LiveCall.tsx`, `tests/test_api.py`
  - Status 13 Dec: done. Checked in the browser: the button mid-sentence, 10 s of unusable audio, Ollama failing, the backend stopping. A handoff from a distressed voice was only tested with a stand-in model, as no computer voice read as distressed.

- [x] **13. Save calls to Postgres** (M, needs: 12)
  - `compose.yaml` runs Postgres only, with the spec's three tables. Plain SQL saves the call, its seconds and its lines. The third chat shows the last call after a reload.
  - Done when: a live call fills all three tables, Dev and Talk save nothing, and a stopped database does not break the call.
  - Check: query the tables after a call; `docker compose down -v` then `up` gives empty tables.
  - Files: `compose.yaml`, `db/schema.sql`, `lucent/store.py`, `api/app.py`, `Chats/ChatsPage.tsx`
  - Status 13 Dec: done. Postgres 17 on port 5433 of this machine only. Writes run on their own thread; with the database stopped a whole call still runs. `call_second.t` counts listened seconds, so it stops while the agent speaks.

**Checkpoint D:** one full call from greeting to handoff, with you on the mic.

## Phase E: finish

- [x] **14. Docs and full run** (M, needs: 13)
  - Rewrite `README.md` (setup on a Mac, four screens) and `ARCHITECTURE.md` (new flow, matrix, endpoints). Add the changes to `HOW_IT_WORKS.md`, update `DEMO.md`, and drop the `guard.ts` rule and other dead lines from both `CLAUDE.md` files.
  - Done when: every command in the README works as written, and all eight success criteria in the spec are checked, with any miss written down.
  - Check: follow the README from a clean start.
  - Files: the docs named above
  - Status 13 Dec: done. Results are in the spec. Still open, by hand: calm and upset calls by real people (checkpoints A and D).
