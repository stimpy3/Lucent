# Tasks: Lucent minimal demo

**Note (14 Dec):** where this file says `main`, it means the full version (commit `4b29ad2`, `main` before this demo was merged).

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

# Part 2: tickets

Spec: [SPEC-demo.md, Tickets](../docs/SPEC-demo.md#tickets). Plan: [plan.md](plan.md#part-2-tickets).

## Phase F: base

- [x] **15. Bring back the right pane** (M, needs: nothing)
  - The old pane and its `Card`, from `main`, in place of today's side panel. Two cards: how they sound (state, five scores, energy, mood), and action, tone, speed and reason. It stays in place for the sample chats, which have no live scores.
  - Done when: everything the side panel shows today is in the pane, and nothing from the old desk that this version lacks. It still fits a 1220 px wide window.
  - Check: checks pass; a live call and both samples in the browser.
  - Files: `Chats/RightPane.tsx`, `ui/Card/Card.tsx`, `Chats/LiveCall.tsx`, `Chats/ChatsPage.tsx`, `Chats/samples.ts`
  - Status 13 Dec: done. It is also there before a call starts. The samples show their state, action and tone, but no scores, because nothing was measured. Below 1200 px wide it narrows to 272 px. Checked with a test voice, not a person.

- [x] **16. Sort words into tickets** (M, needs: nothing)
  - `tickets.py` holds the types table, `sort(text)` (Ollama, fixed JSON shape), `when(words, now)` for the dates, and `close_by()`. No database, no routes.
  - Done when: each type gets its closing date; "in 30 minutes", "Friday", "tomorrow at eleven", "the twentieth" and "ten more days" give the right time, and an unknown phrase gives none. The score on 40 new sentences, written before the prompt is tuned, is in `HOW_IT_WORKS.md` section 14. Under 80%: switch to word rules.
  - Check: tests for dates and types; the 40-sentence run.
  - Files: `lucent/tickets.py`, `lucent/llm.py`, `tests/test_tickets.py`, `tests/ticket_sentences.py`, `docs/HOW_IT_WORKS.md`
  - Status 13 Dec: done. Type right in 33 of 40, date right in 12 of 12, so the model stays. Two questions were taken as tickets and two promises as extensions, so task 19's read-back matters. Amounts are not read: a promise is always for the full 5,000.

- [x] **17. Save tickets** (M, needs: 16)
  - The two tables, sample tickets, "update the open ticket of that type, or make a new one", and the routes `GET /tickets` and `POST /tickets/{number}/close`. Needs one flush.
  - Done when: saving the same borrower and type twice gives one ticket with two events, and a closed ticket is not reopened. With the database stopped nothing breaks.
  - Check: tests; query the tables.
  - Files: `db/schema.sql`, `lucent/store.py`, `lucent/tickets.py`, `api/app.py`, `api/__main__.py`, `tests/test_tickets.py`
  - Status 13 Dec: done, database flushed (it was empty). Six sample tickets, numbers 1 to 6, get fresh dates each time the backend starts, so one closed in a rehearsal comes back. Real tickets start at 101. The saving tests use their own schema in the same Postgres, and are skipped if it is stopped.

**Checkpoint F:** you see the pane and the 40-sentence score, and confirm the types and closing dates.

## Phase G: calls

- [x] **18. Every call leaves a ticket** (M, needs: 15, 17)
  - A handoff, **End call**, no answer to two check-ins, and a closed tab each make or update a ticket. The Ticket card sits at the top of the pane: number, type, close by, status, and whether it is new or updated. The sample chats show theirs.
  - Done when: each ending leaves exactly one ticket, and a handoff ticket carries the reason and needs a person.
  - Check: one test per ending; all of them once in the browser.
  - Files: `api/app.py`, `api/sessions.py`, `lucent/store.py`, `Chats/TicketCard.tsx`, `Chats/LiveCall.tsx`, `Chats/ChatsPage.tsx`, `lib/tickets.ts`, `lib/dev/use-dev-session.ts`, `tests/test_api.py`, `tests/conftest.py`
  - Status 13 Dec: done. Two unanswered check-ins now end the call with a goodbye. If the call locks and the page closes before it can say so, it still gets a handed-off ticket. Until task 19, a call that is not handed off is always "No outcome", whatever the borrower said. Checked in the browser: End call, the button, silence, a closed tab, a reload, and the database stopped. The voice lock is checked by a test only.

- [x] **19. Ava closes the call** (M, needs: 18)
  - The read-back, the yes, the ticket number, goodbye, and the end of the call, all fixed lines at the current tone's speed. She asks for the day when only that is missing. An open ticket is mentioned at the start of the next call.
  - Done when: "I'll pay on Friday", "yes" ends with the right ticket and no handoff; a "no" saves nothing; a lock during the read-back wins; decisions are the same with recognition on or off.
  - Check: those four as tests; pay, call back and extension by hand.
  - Files: `lucent/tickets.py`, `lucent/store.py`, `api/app.py`, `api/sessions.py`, `Chats/LiveCall.tsx`, `tests/test_api.py`, `tests/test_tickets.py`
  - Status 13 Dec: done, tried with a computer voice: a promise, callback, extension, lost job, a missing day, "no" then another day, and a lock during the read-back. Not yet with a person. A yes counts only straight after the read-back. When the tone says not to ask for money, Ava does not ask for the day. Amounts are still not read: always the full 5,000.

**Checkpoint G:** three calls with your own voice: a promise, a callback, and an upset one that still hands off.

## Phase H: page

- [x] **20. Tickets page, table** (M, needs: 17)
  - `/tickets` in the top bar: the table, sorted by closing date, and the chosen ticket's details, history and **Close** button on the right.
  - Done when: a ticket from a live call is there after a reload, samples are marked, and closing one moves it to closed.
  - Check: checks pass; by hand.
  - Files: `app/tickets/page.tsx`, `Tickets/TicketsPage.tsx`, `Tickets/TicketTable.tsx`, `Tickets/TicketDetail.tsx`, `layout/TopBar.tsx`, `lib/tickets.ts`, `ui/Facts/Facts.tsx`
  - Status 13 Dec: done. Closed tickets are listed last. The status column already shows the board's five groups; a late ticket is also marked "late", so one that needs a person is not missed. A ticket cannot be reopened from the page.

- [x] **21. Board view** (S, needs: 20)
  - A **Table / Board** switch. Columns: Needs a person, Overdue, Due today, Upcoming, Closed.
  - Done when: both views show the same tickets, each ticket is in one column, and overdue ones stand out in both.
  - Check: by hand, with a ticket in every column.
  - Files: `Tickets/TicketBoard.tsx`, `Tickets/TicketsPage.tsx`, `ui/SegmentedControl/SegmentedControl.tsx`
  - Status 13 Dec: done. Checked that both views list the same tickets, dates and statuses, with one in every column. The page opens on the table each time. Tickets are not dragged between columns: the status comes from the date and the Close button.

- [x] **22. Docs and full run** (S, needs: 19, 21)
  - README, ARCHITECTURE, DEMO, JUDGE_QA ("do words decide now?", and the RBI hours) and HOW_IT_WORKS. Check the spec's five points.
  - Done when: the results are written in the spec, with any miss.
  - Check: a fresh database and one call of each ending.
  - Files: the docs named above, `Chats/LiveCall.tsx`, `lucent/matrix.py`, `tests/test_matrix.py`
  - Status 13 Dec: done on a separate, throwaway database, so the real calls were kept. All five points met; misses are in the spec. Also cut the one indirect link from the words to the matrix: silence now counts after every line of Ava's, not only after a "?".

# Part 3: the call flow as a graph

Spec: [SPEC-demo.md](../docs/SPEC-demo.md#call-flow-as-a-graph-approved-and-built-13-dec). Plan: [plan.md](plan.md#part-3-the-call-flow-as-a-graph).

## Phase I: move

- [x] **23. Exhaustive latch test** (S, needs: nothing)
  - Take `tests/test_latch_proof.py` from `origin/langgraph-flow`, without its note about `guard.ts`. `latch.py` is not edited.
  - Done when: it passes, and it fails if the latch is deliberately broken once (then undone).
  - Check: `python -m pytest tests/test_latch_proof.py`
  - Files: `backend/tests/test_latch_proof.py`
  - Status 13 Dec: done. Passes on this branch's latch, and failed when crying was taken out of the locking flags.

- [x] **24. The graph, same behaviour** (M, needs: nothing)
  - Add `langgraph==1.3.3`. `Closing` moves to `lucent/flow.py` as a graph: listen, then agreed, read_again, not_noted or sort, then talk, ask_day or read_back. Tracing is switched off there.
  - Done when: a live call says the same lines as before; the ticket and API tests pass with only their import changed; a test lists the graph's edges.
  - Check: `python -m pytest tests`, then `python -m api` starts.
  - Files: `requirements.txt`, `lucent/flow.py`, `lucent/tickets.py`, `api/sessions.py`, `tests/test_flow.py`, `tests/test_tickets.py`
  - Status 13 Dec: done. 206 backend tests pass; in `test_tickets.py` only the import changed. Tried three turns with the real Ollama model. The API code loads, but the backend was not restarted.

**Checkpoint I:** all tests pass and the calls behave as before. Commit here.

## Phase J: new rules

- [x] **25. Latest date** (M, needs: 24)
  - `LATEST_DAYS = 10` next to `OVERDUE`. The `last_date` box offers it once as a fixed line, as a pay-by offer. A later date or "more time" goes there; "no" to it, a later date again, or an action that says slow down reads back an extension.
  - Done when: each of these has a test; `app.py` allows the offer only on "continue" or "push for payment today"; after a lock the graph does not run.
  - Check: `python -m pytest tests`. One old test changes: its "end of this month" (31 Dec) is now past the latest date.
  - Files: `lucent/llm.py`, `lucent/flow.py`, `api/app.py`, `tests/test_flow.py`, `tests/test_tickets.py`
  - Status 13 Dec: done. 217 backend tests pass. Typed to the real Ollama model, 5 of 6 ways of wanting longer heard the latest date; "I can only pay next month" was sorted as smaller instalments and went to a person instead. "Give me one more week" is read back as a pay date. Not tried by voice.

- [x] **26. Going in circles** (S, needs: 25)
  - A new step is asking the day, offering the latest date or reading a ticket back, each the first time. The 4th reply in a row without one offers a call from a person, once, with its own line: "Someone from our team can call you by {day} to talk this through. Shall I note that?"
  - Done when: four replies of small talk get that line, a yes saves a "call from a person" ticket, a no drops it, and it is not offered again. Nothing hands off.
  - Check: `python -m pytest tests`
  - Files: `lucent/flow.py`, `lucent/tickets.py`, `tests/test_flow.py`
  - Status 13 Dec: done. 222 backend tests pass. With the real Ollama model, three questions and a "hmm" got the offer, and "yes" saved a call-from-a-person ticket. Typed, not voice.

**Checkpoint J:** the spec's six points, apart from the live call.

## Phase K: finish

- [x] **27. Docs and live run** (S, needs: 26, you on the mic)
  - The graph in `ARCHITECTURE.md`; `HOW_IT_WORKS.md`; `JUDGE_QA.md` ("can a model make Ava do something you did not draw?"); results in the spec.
  - Done when: "I can pay next month" hears the latest date and "yes" leaves a pay-by ticket for it, on a live call.
  - Check: one call by voice; with no person available, a computer voice, written down as such.
  - Files: `docs/ARCHITECTURE.md`, `docs/HOW_IT_WORKS.md`, `docs/JUDGE_QA.md`, `docs/SPEC-demo.md`
  - Status 13 Dec: docs done. The call was run with computer voices through the API, not in the browser or by a person, and it found one sorting miss, now fixed. 230 backend tests pass. **Still open: one call with your own voice.**

# Part 4: parts brought back from `main`

Spec: [SPEC-demo.md](../docs/SPEC-demo.md#v2-parts-brought-back-from-main). Plan: [plan.md](plan.md#part-4-parts-brought-back-from-main).
Every frontend task also passes `cd frontend && npm run typecheck && npm run build`. `main`'s files are read with `git show main:<path>`.

## Phase L: what was asked for

- [x] **28. Handoff popup and banner** (M, needs: nothing)
  - `POST /calls` returns `borrower` and `overdue`. A `<dialog>` popup on every handoff, closed only by **Take the call** or **Send to Rosa Lindqvist** (one chat line each, marked simulated). A red banner stays on the chat.
  - Done when: the button, a latched record, a stopped backend and a failed reply each open it; Escape does not close it; it shows while a sample chat is open; a locked call reloaded from the database shows the banner only.
  - Check: `python -m pytest tests/test_api.py`, then by hand in the browser.
  - Files: `api/app.py`, `tests/test_api.py`, `lib/dev/types.ts`, `Chats/HandoffPopup.tsx` (new), `Chats/LiveCall.tsx`
  - Status 13 Dec: done. 231 backend tests pass. In the browser with a synthetic tone, saving off: the button, a latch (poor audio) and a lost connection each opened it, three Escapes did not close it, it showed over a sample chat, and both buttons added their line. **Not tried:** a failed reply, and a locked call reloaded from the database. The running backend needs a restart to send the borrower's name.

- [x] **29. Allowed actions** (S, needs: 28)
  - The six actions in "Action and tone", from the last record's `allowed`: the one in force dark, blocked ones struck through, "pressure" tagged, one line saying why.
  - Done when: after a lock only "hand off to a human" is allowed, however it locked; before any speech nothing looks allowed that the backend has not sent.
  - Check: by hand.
  - Files: `Chats/ActionGrid.tsx` (new), `Chats/RightPane.tsx`, `Chats/LiveCall.tsx`, `types/desk.ts`
  - Status 13 Dec: done. Seen with pressure blocked, pressure open and locked.

- [x] **30. Voice over time** (M, needs: 29)
  - `LineChart` from `main`. A card with energy, mood, calm, angry and distressed (`scores`), in seconds listened, shaded from the lock. Sample and reloaded chats say there is no graph.
  - Done when: silence leaves a gap; hovering reads a second; the shading starts at the first latched record, or the last record if the button locked it; a call past 300 s still draws across the full width.
  - Check: by hand, with speech.
  - Files: `ui/LineChart/LineChart.tsx` (new), `Chats/VoiceChart.tsx` (new), `Chats/RightPane.tsx`, `Chats/LiveCall.tsx`, `ui/Card/Card.tsx`
  - Status 13 Dec: done. Five charts drew, with gaps and shading, on the synthetic tone. **Not tried:** a real voice, and a call past 300 s.

**Checkpoint L:** tests, typecheck and build pass; one live call shows the graph and ends in the popup. You look before phase M.

## Phase M: easy wins

- [x] **31. Turns, update time, red flags** (S, needs: 30)
  - Turn rows from `record.turn`; last, median and 95th percentile of `record.ms` with `summarise`; "Sudden calm after anger" and "No reply to a question" with the second first raised.
  - Done when: each shows a plain line when there is nothing yet; times above 500 ms are marked.
  - Check: by hand, against Dev for the same kind of call.
  - Files: `Chats/CallStats.tsx` (new), `Chats/LiveCall.tsx`, `Chats/RightPane.tsx`
  - Status 13 Dec: done. Seen in the browser on a synthetic tone: one turn, a no-reply flag, median 185 ms. **Not tried:** against Dev, and a time over 500 ms.

- [x] **32. Vulnerable borrower switch** (XS, needs: 31)
  - A tick box beside **Start talking live** and **Start a new call**, sent as `vulnerable=1`. The pane says "no pressure".
  - Done when: with it ticked, calm speech never opens a pressure action.
  - Check: `python -m pytest tests -k vulnerable`, then by hand.
  - Files: `Chats/LiveCall.tsx`, `Chats/ActionGrid.tsx`
  - Status 13 Dec: done. With it ticked, calm speech left both pressure actions blocked. The ticket flow may still offer such a borrower the latest pay date, as it does on any "continue".

- [x] **33. Ethics and fairness note** (S, needs: nothing)
  - A top-bar button opening `main`'s note, rewritten so every line is true of this branch.
  - Done when: it says that words are used for replies and tickets and never for the decision, what is saved and that audio is not, and that the person is simulated.
  - Check: each line read against `docs/ARCHITECTURE.md`; by hand.
  - Files: `layout/EthicsNote.tsx` (new), `layout/TopBar.tsx`
  - Status 13 Dec: done. Opened in the browser; Escape and Close shut it.

**Checkpoint M:** tests, typecheck and build pass. Make a call with your own voice before going on.

## Phase N: finish

- [ ] **34. Play a recorded take on Dev** (M, needs: checkpoint M, only if there is time)
  - Choose a file; the browser turns it into 16 kHz mono and sends it through `POST /calls/{id}/audio` in pieces of at most 30 s, on a new call.
  - Done when: two takes can be played one after the other, each with its own latch; a file that is not audio gives a plain error. The screen says "team recordings only".
  - Check: by hand with two takes of the same words.
  - Files: `lib/dev/mic.ts`, `lib/dev/use-dev-session.ts`, `Dev/DevPage.tsx`

- [ ] **35. Docs and full run** (S, needs: 33, and 34 if built)
  - ARCHITECTURE, DEMO, DELIVERABLES and HOW_IT_WORKS; results and misses in the spec.
  - Done when: the spec's seven points are checked, with any miss written down.
  - Check: `python -m pytest tests`, typecheck, build, one call of each handoff.
  - Files: the docs named above
  - Status 13 Dec: docs done; results in the spec. **Still open:** a real voice, a failed reply, and the comparison with Dev.

# Part 5: borrower profiles

Spec: [SPEC-demo.md](../docs/SPEC-demo.md#v3-the-borrowers-profile-joins-the-matrix). Plan: [plan.md](plan.md#part-5-the-borrowers-profile-joins-the-matrix).
Every task also passes `cd backend && .venv/bin/python -m pytest tests`; frontend ones pass `npm run typecheck && npm run build`.

## Phase O: three people

- [x] **36. Profiles in code and database** (S, needs: nothing)
  - `profiles.py` holds the three rows and the four traits. `db/borrower.sql` makes the table; the backend upserts the rows at start. `GET /borrowers` returns them with their traits and "what this changes".
  - Done when: a restart leaves three rows and keeps calls and tickets; with the database stopped the list still comes, from code; each trait has a test.
  - Check: `pytest tests/test_profiles.py tests/test_store.py`, then `psql` on the demo database.
  - Files: `lucent/profiles.py` (new), `db/borrower.sql` (new), `lucent/store.py`, `api/app.py`, `tests/test_profiles.py` (new)
  - Status 13 Dec: done. `/borrowers` returns traits; the "what this changes" lines come with task 39, when they are true. The demo database is seeded when the backend is restarted.

- [x] **37. Each borrower's call** (M, needs: 36)
  - `POST /calls?borrower=`: own greeting, facts and notes in the reply model's instructions, own amount in every read-back and ticket, call and tickets under their name. `GET /calls/latest?borrower=`.
  - Done when: each has these in a test; an unknown borrower is a plain error; without one, calls are as today; 10 real replies for each are read and name no history unasked.
  - Check: `pytest tests`, then the replies by hand with Ollama.
  - Files: `lucent/llm.py`, `lucent/tickets.py`, `lucent/flow.py`, `api/app.py`, `api/sessions.py`
  - Status 13 Dec: done. 243 backend tests pass. The vulnerable rule (never pushed, no latest date) is in already, brought forward from 39 so Suresh is never pushed meanwhile. In small runs of 20 replies, a made-up date or "last call" showed in 0 to 2 with a profile and in the plain call.

- [x] **38. Choose a borrower on Chats** (M, needs: 37)
  - The three replace "Live call" in the list; the samples stay. A Profile card with details, history and "What this changes". While a call is on, the other two cannot start one. The popup shows the right name and amount.
  - Done when: each can be called and shows their own last call after a reload; switching to a sample and back keeps the live call.
  - Check: by hand in the browser.
  - Files: `Chats/ChatsPage.tsx`, `Chats/LiveCall.tsx`, `Chats/ProfileCard.tsx` (new), `lib/dev/use-dev-session.ts`, `lib/dev/types.ts`
  - Status 13 Dec: built. Tried in the browser with a synthetic tone against a stand-in backend that saves nothing: three borrowers listed, Priya's and Suresh's calls started with their own greetings, the others could not start meanwhile, switching to a sample kept the call, the popup showed Suresh and ₹34,500. Not seen in the browser: a last call coming back after reload (tested in the API only). Not tried: a real voice (Checkpoint O).

**Checkpoint O:** three people can be called and sound different in words. You make one call with your own voice.

## Phase P: the matrix

- [x] **39. Profile in the matrix: pace, firmness, no pressure** (M, needs: 38)
  - Senior: 0.85 of each speed, never under 0.75, and simple explaining words. Unlikely to pay: firm and direct once pressure is open, to the point before; latest date 5 days. Vulnerable: latch's vulnerable flag, no latest date.
  - Done when: each has a test; over random runs no profile opens pressure earlier or locks later than none; `profiles` is in the import test; records are the same with recognition on and off.
  - Check: `pytest tests`
  - Files: `lucent/matrix.py`, `lucent/pipeline.py`, `lucent/flow.py`, `api/sessions.py`, `tests/test_matrix.py`
  - Status 13 Dec: done. 255 backend tests pass; typecheck and build pass. Seen in the browser with a stand-in backend: the "What this changes" lines and Suresh's greeting at 0.85. The senior wording is pace only (it made the reply model invent things). The HNI handoff line joins the card with task 40. With a real voice: not tried.

- [x] **40. Early handoff for HNI** (S, needs: 39, and a real call made)
  - 5 speaking seconds in a row of stressed, angry, resigned, distressed or unsure request a handoff. The reason says "needs help: tense for 5 seconds (priority customer)".
  - Done when: the 5th such second locks an HNI call and not another; 4 and a calm one do not; the reason is the same in the record, the reply, the saved call and the popup; `latch.py` is unchanged.
  - Check: `pytest tests/test_matrix.py tests/test_api.py`
  - Files: `lucent/matrix.py`, `lucent/pipeline.py`, `api/app.py`, `tests/test_matrix.py`, `tests/test_api.py`
  - Status 13 Dec: done, built before a real call at the user's choice. 261 backend tests pass; `latch.py` and `policy.py` unchanged. Seen in the browser with a stand-in model that always hears anger: Priya's popup opened with the reason. Not tried: whether a real neutral voice reads as angry for 5 s and hands her off. Try that first; raise `HNI_TENSE_S` in `profiles.py` if so.

- [x] **41. Profile on the Matrix screen** (S, needs: 40)
  - "No profile" or one of the three beside Try it, and a table of the traits. `POST /matrix/run` takes `borrower`.
  - Done when: five "angry" clicks hand off for Priya only; the same calm run gives Rahul the firm tone and Suresh no pressure.
  - Check: by hand.
  - Files: `Matrix/MatrixPage.tsx`, `api/app.py`, `lucent/matrix.py`
  - Status 13 Dec: done. Seen in the browser: five angry hands off Priya only; the calm run gives Rahul the firm tone and Suresh "Continue" at 0.85.

**Checkpoint P:** the spec's points 2, 3 and 4 show on the Matrix screen.

## Phase Q: finish

- [x] **42. Ethics note, docs, full run** (S, needs: 41)
  - Remove the Vulnerable box. Add the profile to the ethics note (what it may and may not change, age and wealth). README, ARCHITECTURE, DEMO, JUDGE_QA, DELIVERABLES, HOW_IT_WORKS; results in the spec.
  - Done when: the spec's six points are checked, with any miss written down.
  - Check: typecheck, build, one call to each borrower.
  - Files: `Chats/LiveCall.tsx`, `layout/EthicsNote.tsx`, the docs named above
  - Status 13 Dec: box removed from Chats (Dev keeps its own flag), ethics note and docs updated, results in the spec. Still open: a real call to each borrower.

## Phase R: a temporary profile (spec V4)

- [x] **43. Profile form on the Matrix screen** (S)
  - Status 13 Dec: done. 267 backend tests, typecheck and build pass. Tried in the browser: typed 70 with 2 broken promises (firm tone at 0.94), ticked Vulnerable (pressure gone), HNI with five angry (handed off).
  - Files: `Matrix/ProfileForm.tsx`, `Matrix/MatrixPage.tsx`, `api/app.py`

# Part 6: a real phone call

Plan: [plan.md](plan.md#part-6-a-real-phone-call). Built on 13 Dec; nothing here is committed.

## Phase S: the phone

- [x] **44. A SIP phone that answers** (M)
  - Done when: Linphone on an iPhone logs in and calls it, and the audio arrives in both directions.
  - Check: 12 tests in `tests/test_phone.py` (offer, replies, audio gaps, late packets, interruption). Real calls: the first try with pyVoIP got 14 s of audio from 20 s; with our own code the calls ran for their full length and ended in tickets (audio loss was not measured again).
  - Files: `backend/phone/sip.py`
  - Status 13 Dec: done. Linphone must have media encryption set to None, or it hangs up at once.
- [x] **45. The call loop** (M, needs: 44)
  - Done when: a phone call greets, listens, answers in the tone, agrees a ticket, or hands off.
  - Check: real calls ended in tickets 102, 104, 105 and 106, and in a lock.
  - Files: `backend/phone/__main__.py`
- [x] **46. The Chats page follows the call** (M, needs: 45)
  - Done when: a phone call appears in the list by itself, with its transcript, scores, tone, ticket and the handoff popup.
  - Check: backend tests for `/calls/phone` and `/calls/{id}/follow`; a screenshot of an ended call.
  - Files: `api/app.py`, `api/sessions.py`, `Chats/PhoneCall.tsx`, `Chats/ChatsPage.tsx`
- [x] **47. The caller can interrupt** (S, needs: 45)
  - Check: one real interruption; a test for the loudness rule.
  - Files: `backend/phone/barge.py`, `backend/phone/__main__.py`
- [x] **48. Ava's voice is Kokoro** (S, needs: 45)
  - Check: 9 s of speech in 0.9 s on this Mac; a real call, "it was good".
  - Files: `backend/phone/tts_worker.py`, `backend/phone/__main__.py`
- [ ] **49. A call to each borrower, and calm calls counted** (S, needs: 48)
  - Done when: each of the three borrowers is called with `--borrower`, and 5 or 6 calm calls show how often the latch locks without a reason.

# Part 7: before the finals

Plan: [plan.md](plan.md#part-7-before-the-finals-14-dec).

## Phase T: code

- [x] **50. Distress ends pressure for the rest of the call** (S)
  - Done when: after one confident distressed reading, no later input allows an escalation; no new handoffs result.
  - Check: a multi-second test; the exhaustive latch walk covers the new state.
  - Files: `lucent/latch.py`, `tests/test_latch.py`, `tests/test_latch_proof.py`
- [x] **51. Ava sets no deadline after distress** (S, needs: 50)
  - Done when: neither Ava offers the latest date or asks the last question once distress was heard.
  - Check: tests for both reply paths.
  - Files: `api/app.py`, `lucent/matrix.py`, `tests/test_api.py`, `tests/test_ava.py`
- [x] **52. Play a recorded take on Dev** (M; this is task 34)
  - Done when: a chosen audio file is heard aloud and drives the affect graph, state, latch and action in real time; a file that is not audio gives a plain error.
  - Check: typecheck, build, two files played one after the other in the browser.
  - Files: `lib/dev/mic.ts`, `lib/dev/use-dev-session.ts`, `Dev/DevPage.tsx`

### Checkpoint T
- [x] Backend tests, typecheck and build pass

## Phase U: say what is true

- [x] **53. Ethics note and on-screen rules match the code** (S, needs: 51)
  - Files: `layout/EthicsNote.tsx`, `Dev/DevPage.tsx`
- [x] **54. Results table in this branch, with its settings** (M)
  - Done when: one row per success metric with value, test set, baseline, settings and the commit that reproduces it.
  - Files: `docs/RESULTS.md`, `docs/REPORT.md`, `docs/DELIVERABLES.md`
- [x] **55. Demo script and docs match the code** (M, needs: 51, 52, 54)
  - Done when: every demo step was checked against the matrix; no document says words never affect a handoff.
  - Files: `docs/DEMO.md`, `docs/README.md`, `docs/ARCHITECTURE.md`, `docs/JUDGE_QA.md`, `docs/HOW_IT_WORKS.md`

Status 14 Dec: 50 to 55 built and checked; committed locally, not pushed (58 is the push). 52 was tried with generated tones, not a voice. REPORT.md was then rewritten whole.

## Phase V: needs people

- [ ] **56. Record the matched pair** (S, needs: 52, people) — the recording sheet is in `docs/DEMO.md`
  - Done when: two takes of the same words, with written consent, give different results on Dev.
- [ ] **57. Calm calls counted** (S, needs: 50, people; finishes task 49)
  - Done when: 6 calm calls, 2 to each borrower, are tallied in `docs/DEMO.md` with how many locked.

## Phase W: hand in

- [ ] **58. Commit and push `demo/soumil`** (needs: Soumil's yes)

## Review, 14 Dec (five axes over the diff)

- [x] Required: the Talk screen worked out "distress heard" itself; the backend now sends it (`trace.latch.distress_heard`)
- [x] Optional: a take that was replaced or failed to start left its audio context open; a lost backend left the take "running"
- [x] Tests checked by breaking the rule in three places: each break failed a test
- [x] REPORT.md rewritten; its headline call numbers recomputed from the saved results at `e8f7b1e`
- Noted, not changed: distress heard while a Sarvam reply is being written does not reword that one reply (the latch is still re-checked)

## Phase X: last changes (15 Dec)

- [x] **59. Commit the review's four safety fixes** (S)
  - Done when: warm-up distress ends pressure; no calm assumed in warm-up; no push after it is withdrawn; offline sentences are checked.
  - Check: backend tests.
- [x] **60. Screens reachable from this laptop only** (XS)
  - Done when: `next dev` and `next start` listen on 127.0.0.1; localhost:3000 works, the network address is refused.
  - Files: `frontend/package.json`
- [x] **61. Ready the matched pair** (S; the recording itself is task 56)
  - Done when: a recorded take cannot be committed by accident, and Play a take on Dev is checked with an `.m4a` file.
  - Files: `.gitignore`, `docs/DEMO.md`
- [x] **62. Small wins** (S)
  - Done when: Ava's Hindi lines do not assume a woman borrower; a server error does not send its internals to the browser; the stale comment, note and latency row are right.
  - Files: `voice_lines.json`, `api/app.py`, `lucent/agent.py`, `docs/RESULTS.md`
- [x] **63. Simplify the code added by task 59** (XS)
  - Done when: same behaviour, tests unchanged and passing.

### Checkpoint X
- [x] Backend tests, typecheck and build pass; screens load; one call end to end
- Added during the check: a Sarvam Hindi reply addressed a male borrower as a woman; such a sentence is now replaced

- [x] **64. Push `main`** (replaces task 58: `demo/soumil` was merged by PR 3)

## Phase Y: talking over Ava (spec: docs/SPEC-barge-in.md)

- [x] **65. Count talk-overs and ease off** (M)
  - Done when: spec success criteria 3 to 6 hold in tests.
  - Files: `lucent/matrix.py`, `lucent/pipeline.py`
- [x] **66. Report a cut: route and phone** (S, needs: 65)
  - Done when: `POST /calls/{id}/interrupted` counts; the phone reports its cuts and never cuts the opening.
  - Files: `api/app.py`, `phone/__main__.py`, `phone/barge.py`
- [x] **67. Stop Ava on Talk and Chats** (M, needs: 66)
  - Done when: speech over an ordinary line stops her; opening, handoff and goodbye play through; there is a switch.
  - Files: `frontend/src/lib/dev/`, `TalkPage.tsx`, `LiveCall.tsx`, `CallSetup.tsx`
- [x] **68. Docs say what runs** (S, needs: 67)
- [ ] **69. Rehearse with headphones, then merge `barge-in`** (needs: people)

## Phase Z: fewer false handoffs (plan.md Part 6)

- [x] **70. Count only clear distress towards the lock** (S)
  - Done when: latch tests pass, including the exhaustive walk. Files: `lucent/latch.py`, its tests
- [x] **71. Notice stage behind `LUCENT_NOTICE=1`** (M, needs: 70)
  - Done when: 3 of 5 sets a one-way notice that ends pressure; 6 of 8 locks; off by default. Files: `latch.py`, `matrix.py`, `pipeline.py`, `api/`
- [x] **72. Show the notice on the screens** (M, needs: 71)
  - Done when: typecheck, frontend tests and build pass; the notice shows on a live call. Files: `frontend/src/components/`
- [x] **73. Both modes on the 50 tapes** (S, needs: 71)
  - Done when: each mode's counts are measured through the real API.
- [x] **74. Docs** (S, needs: 73)
- [ ] **75. Rehearse the upset take with the live microphone, pick a mode** (needs: people)
