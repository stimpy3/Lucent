# Implementation plan: Lucent minimal demo

**Note (14 Dec):** where this file says `main`, it means the full version (commit `4b29ad2`, `main` before this demo was merged).

Source spec: [docs/SPEC-demo.md](../docs/SPEC-demo.md). Tasks with their checks: [todo.md](todo.md).

Status: part 1 (tasks 1–14) is built; real voices are still to be tried. Part 2, tickets (tasks 15–22), was approved on 13 Dec and is being built.

## Overview

Cut the app down to four screens (Chats, Talk, Matrix, Dev), then add what is new: a small Ollama model that talks, a matrix that sets its tone, a live call with handoff, and a three-table Postgres database in Docker.

**The bar is a working demo on one laptop.** Simple code, the fewest files. No login, permissions, rate limits, retries, migrations, CI, or handling for cases the demo cannot reach. The one rule that is not relaxed is the safety latch, because the brief asks for it.

## Decisions

- **Cut first, then build.** New screens go into a small codebase, and nothing is built on code that is about to go.
- **Check the risky part first.** If the emotion model cannot keep up on this Mac, the engine changes before anything depends on it.
- **The latch stays as it is.** `latch.py`, `policy.py`, `flags.py` and `CRY_CUT` are not edited. `matrix.py` only turns their answer into a tone.
- **One reply function.** Talk calls it with no tone, the live call with one. After a lock it is not called at all.
- **The "more persistent" tone is on by default** in live calls, so it shows whenever the latch allows it.
- **The database comes after the live call works.** If it is down, the call still runs and the screen says it was not saved.
- **One commit per task** on `demo/soumil`. Nothing is pushed or merged unless you ask.

## Order

```
1 set up Mac ─> 2 model keeps up?
                     │
3 cut frontend ─> 4 Talk + Ollama ─> 5 move model code ─> 6 cut backend
                                                              │
                        ┌─────────────────────────────────────┤
              7 matrix rules ─> 8 Matrix screen         9 five scores
                        │                                     │
                        └──> 10 Chats page ─> 11 live call <──┘
                                                  │
                                 12 handoff ─> 13 database ─> 14 docs, full run
```

Tasks 3 and 5 to 9 do not need the GRU weights, so they can go ahead while you get them.

## Phases

| Phase | Tasks | At the end |
|---|---|---|
| A. Ready | 1–2 | Everything runs here, and we know which engine to use |
| B. Small | 3–6 | Talk and Dev work in a much smaller codebase |
| C. Decide | 7–9 | Matrix screen works, five scores on Dev |
| D. Live call | 10–13 | Full call with tone changes, handoff and saved rows |
| E. Finish | 14 | Docs match the code, every success criterion checked |

## Risks

| Risk | Impact | What we do |
|---|---|---|
| emotion2vec+ large, Whisper, Ollama, Postgres and the browser share 8 GB | High | Task 2 measures it. Then in order: the Mac's GPU, Whisper `base`, `e2v-base` |
| GRU weights not available | High | `e2v-base` with one flag. Stressed and resigned cannot be shown |
| The small model ignores its tone or asks for money anyway | Medium | Short prompt, short replies. Slower speech works whatever it says, and after a lock it is not called |
| A calm voice is read as distressed on this mic | Medium | Try two or three voices in task 2. Thresholds are not changed without asking |
| The agent's voice is picked up by the mic | Medium | The mic is ignored while it speaks, as today. Use headphones |
| Finals start on 15 Dec and need a matched pair and results table | High | Not in this plan. They still come from `main` |

## Docs removed on 13 Dec

All are still on `main`. Merging this branch would delete them there too.

| Removed | Why |
|---|---|
| `PLAN.md` | Day plan for 5–14 Dec. Demo rules and scripts are in `docs/DEMO.md`. **Its locked-test rules and open team decisions are unfinished: use the copy on `main`** |
| `docs/PLAN.md`, `docs/SPEC.md` | The 10 Dec backend work, replaced by this plan and spec |
| `docs/FEATURES.md` | Described the screens being removed |
| `docs/DATA.md`, `docs/QA.md` | Short copies of `DATASETS.md` and `JUDGE_QA.md` |
| `Lucent_Abstract.md` | The submitted PDF is in `docs/` |

Kept because the finals need them: `HOW_IT_WORKS`, `DATASETS`, `JUDGE_QA`, `MODEL`, `DEMO`, `DELIVERABLES`, `REPORT` and the PDFs. `README` and `ARCHITECTURE` are rewritten in task 14.

## Needed from you

1. Reinstall Docker Desktop.
2. An OK to install Python 3.11 and Node with Homebrew.
3. Log in to Hugging Face and download the GRU weights.

# Part 2: tickets

Spec: [SPEC-demo.md, Tickets](../docs/SPEC-demo.md#tickets).

## Overview

Bring back the old right pane, then give every call an ending: Ava agrees a ticket with the borrower and closes the call herself, and all tickets show on a new page as a table or a board.

## Decisions

- **The pane comes first**, as asked, with only what this version already shows. The ticket card is added to it later.
- **The latch is not touched.** Words can open a ticket; they cannot stop or cause a handoff.
- **The model sorts, code decides.** The small model names the type and copies the date words. Code works out the date, checks that nothing is missing and writes every line about a ticket, so Ava cannot promise an extension or invent a date.
- **Nothing is saved without a yes**, because the model sometimes hears a ticket where there is none.
- **One open ticket per borrower and type.** A second call updates it. The live call is always the same demo borrower, so this shows on the second call.
- **Reuse the old promises page.** Table, board, columns and detail come from `main`, with fewer parts: no URL filters, no store library.
- **No new packages.** Dates are read by a small function that knows the phrases we list, and asks again when it does not.

## Order

```
15 right pane ──────────────────────┐
                                    ├─> 18 every call leaves a ticket ─> 19 Ava closes the call ─┐
16 sort words into tickets ─> 17 save tickets ──┬────────────────────────┘                        ├─> 22 docs, full run
                                                └─> 20 tickets table ─> 21 board ─────────────────┘
```

15 and 16 do not depend on each other. 20 and 21 can be built before or after 18 and 19.

## Phases

| Phase | Tasks | At the end |
|---|---|---|
| F. Base | 15–17 | The pane is back; tickets can be made, dated and saved |
| G. Calls | 18–19 | Every call leaves a ticket, and Ava closes calls herself |
| H. Page | 20–22 | Table, board, docs |

Each phase leaves a demo that works, so we can stop after any of them.

## Risks

| Risk | Impact | What we do |
|---|---|---|
| Finals start on 15 Dec, and real voices are still untested | High | Test a real voice before starting. If time runs out, stop after task 18: every call already leaves a ticket |
| The model sorts real speech worse than our 25 sentences | High | Task 16 measures it on 40 new sentences before anything is built on it. If it is under 80%, use word rules like `dialog.py` on `main` |
| Whisper mishears a day or number | Medium | The read-back says it aloud, and a "no" drops it |
| "Yes" is taken as agreement to something else | Medium | It only counts straight after a read-back |
| Judges read it as "words decide after all" | Medium | Say it plainly: the voice decides safety, the words fill in the form. The identical-decisions test stays |
| An angry or resigned borrower agrees just to get off the phone | Medium | That ticket is marked "needs a person" |

## Questions for you

Each has a default I will use unless you say otherwise.

1. **Borrower asks for a person:** make a "call from a person" ticket (default), or hand off live? Today saying it does nothing; only the button works.
2. **After a yes, the call ends by itself** (default), or waits for **End call**?
3. **The closing dates** in the types table are my choices. Change any.

# Part 3: the call flow as a graph

Spec: [SPEC-demo.md, Call flow as a graph](../docs/SPEC-demo.md#call-flow-as-a-graph-approved-and-built-13-dec). Approved 13 Dec with its three defaults: the latest date is 10 days from the call, a call going in circles gets a ticket for a person, and this branch keeps its own safety rules.

## Overview

Ava's turn on a live call moves into one LangGraph graph, taken in shape from `origin/langgraph-flow`, then gains a latest payment date and an ending for a call that goes in circles.

## Decisions

- **Same behaviour first, new rules after.** The graph replaces `Closing.hear` with the ticket tests unchanged, so a later failure belongs to a rule, not to the move.
- **`Closing` moves to `lucent/flow.py`.** It holds what the call remembers; `tickets.py` keeps types, dates and fixed lines. LangGraph keeps nothing between turns.
- **The graph has no hand-off box.** `api/app.py` checks the latch before and after it, as today.
- **The action decides whether a date may be offered**, not the tone's wording: only "continue" or "push for payment today".
- **Tracing is switched off in code**, so an environment variable on the laptop cannot send the borrower's words out.

## Order

```
23 latch test (on its own)
24 graph, same behaviour ─> 25 latest date ─> 26 going in circles ─> 27 docs, live run
```

Tasks 25 and 26 both edit `flow.py`, so they run one after the other.

## Risks

| Risk | Impact | What we do |
|---|---|---|
| Finals start on 15 Dec, and real voices are still untested | High | The graph changes nothing a judge sees until task 25. If time runs out, stop after 24, or leave the branch as it was before it |
| `langgraph` fails to install or import on this Mac | Medium | Find out first in task 24. If it does, keep the `if`/`else` and tell you |
| The small model calls "next month" something other than a pay date or more time, so no date is offered | Medium | Try it by voice in task 27; the reply model talks as today |
| Four replies of small talk offer a person too soon | Medium | It is only a read-back, and a "no" drops it. Raise the count if rehearsals show it |

## Not in this part

Sarvam, Groq, Hindi, the vulnerable-borrower line, "possibly evading", "words say yes, voice does not", the hand-off card, and the 12 Dec safety rules. Tasks 21 (board) and 22 (docs) from part 2 are still open.

# Part 4: parts brought back from `main`

Spec: [SPEC-demo.md, V2](../docs/SPEC-demo.md#v2-parts-brought-back-from-main). Approved 13 Dec with its three defaults. Tasks: [todo.md](todo.md#part-4-parts-brought-back-from-main).

## Overview

Show what the latch already decides: a handoff popup and banner, the allowed actions, charts of the voice over time, a few small cards, the vulnerable switch and the ethics note. An audio file on Dev comes last, and only if there is time.

## Decisions

- **Screens only.** The one backend change is that `POST /calls` also returns `borrower` and `overdue`. Nothing that decides is edited.
- **Draw from `useDevSession`'s records.** No store library, no `guard.ts`, no scripted calls.
- **Popup first:** it is what was asked for and a judge cannot miss it.
- **One commit per task,** so we can stop after any of them.

## Order

```
28 popup ─> 29 actions ─> 30 charts ─> 31 turns, time, flags ─> 32 vulnerable ─> 33 ethics ─> 35 docs, full run
                                                                                 34 audio file (only if time) ┘
```

One after the other: most of them edit `Chats/LiveCall.tsx` or `Chats/RightPane.tsx`.

## Checking without a person

The popup can be tried with **Talk to a person**. The charts and turns need speech: play a computer voice into the live call and write down that it was one, as before. It does not replace a call by a team member.

## Risks

| Risk | Impact | What we do |
|---|---|---|
| Finals start on 15 Dec, and real voices are still untested | High | Stop after any task. Make a real call before task 34 |
| The right pane gets too long to see at once | Medium | Keep the order: ticket, state, action, charts. Check at 1280 px wide |
| The popup is hidden while a sample chat is open | Medium | It sits outside the part that is hidden. Task 28 checks it |
| A browser resamples an audio file differently from training | Low | The backend still applies the telephone line. Compare one take with the mic (task 34) |

# Part 5: the borrower's profile joins the matrix

Spec: [SPEC-demo.md, V3](../docs/SPEC-demo.md#v3-the-borrowers-profile-joins-the-matrix). Approved 13 Dec with its three defaults. Tasks: [todo.md](todo.md#part-5-borrower-profiles).

## Overview

Three seeded borrowers can be called. First each one sounds like themselves (greeting, facts, amount), then the profile changes what the matrix does (pace, firmness, no pressure), then the early handoff.

## Decisions

- **One file holds the people and the rules about them,** `lucent/profiles.py`. It imports nothing that sees words, and the import test says so.
- **The table is in its own file,** `db/borrower.sql`, run by the backend at each start, so an existing database needs no flush.
- **The matrix keeps its tones as they are** and changes pace and wording only when a tone is read out. The code compares tones by identity (`is PERSISTENT`, `is CHECK_IN`), so changed copies must not be stored.
- **The latch is not edited.** The early handoff is the matrix requesting "hand off to a human". The latch's reason then reads "handed off on request", so the matrix keeps the true reason and every screen reads it from the matrix.
- **No profile behaves as today.** Talk, Dev and the existing tests pass none.

## Order

```
36 data ─> 37 dialogue ─> 38 choose on Chats ─> 39 tones ─> 40 early handoff ─> 41 Matrix screen ─> 42 ethics, docs, full run
```

One after the other: they share `api/app.py`, `matrix.py` and `LiveCall.tsx`.

## Risks

| Risk | Impact | What we do |
|---|---|---|
| Finals start on 15 Dec, and real voices are still untested | High | Each task leaves a working demo. After 38 there are three people; after 39 they differ by rule. Make a real call before 40 |
| Priya is handed off for speaking normally, as a neutral voice often reads as angry | High | Task 40 comes late and can be left out. Raise the 5 seconds if a real voice shows it |
| The small model repeats a borrower's history or hardship aloud | Medium | Notes are written as instructions, not facts about the person. Task 37 reads 10 replies for each |
| The early handoff reaches the screen with the wrong reason | Medium | Task 40 tests the reason in the record, the reply, the saved call and the ticket |

# Part 6: a real phone call

Built and tried on 13 Dec. Tasks: [todo.md](todo.md#part-6-a-real-phone-call).

## The problem

One laptop was the microphone and the speaker, so Ava's voice would have been scored as the borrower's emotion. The browser call ignores the mic while Ava speaks, which makes it turn by turn, with no interrupting, and it does not look like a phone call.

## What was built

An iPhone running Linphone calls the laptop over the same Wi-Fi. A small SIP phone in `backend/phone/` answers, and runs the call through the same backend routes the Chats page uses. Ava speaks with Kokoro, down the line. The caller can talk over her. The Chats page shows the call live.

## Decisions

- **Our own SIP code, not a phone server.** Asterisk is not in Homebrew. `pyVoIP` was tried first and dropped: it cuts the audio to 8 bits, which is too coarse for the quiet-speech checks, and it loses timing. `phone/sip.py` is about 200 lines: one call at a time, G.711 mu-law, 20 ms packets, 16-bit audio.
- **The same routes as the browser.** The bridge posts audio to `/calls/{id}/audio`, asks `/reply` after a pause, and uses `/handoff` and `/stop`. The latch and the matrix are not edited.
- **No Twilio, no Edesy.** Twilio's trial blocks `<Stream>` (its voice trial page lists it among the blocked verbs), and Edesy needs KYC and a rented number. A real number stays a slide.
- **Follow, not drive.** The Chats page only reads the call (`GET /calls/phone`, `GET /calls/{id}/follow`). The bridge is the only thing that talks to the call.
- **Kokoro in its own process**, in `.venv-tts` as for the earlier voice clips, kept loaded. The Mac's `say` voice is the fallback.
- **The caller can interrupt any ordinary line**, not the goodbye or the hand-off line.

## Order

```
44 SIP phone ─> 45 call loop ─> 46 follow on Chats ─> 47 interrupt ─> 48 Kokoro ─> 49 calls to each borrower (open)
```

## Risks

| Risk | Impact | What we do |
|---|---|---|
| The phone line (8 kHz) makes a calm voice read as distressed, and the latch locks for no reason | High | Not measured. Make 5 or 6 calm calls and count the locks before the finals. Thresholds are not changed without asking |
| The phone on speaker leaks Ava back in and cuts her off | Medium | Use the earpiece, or raise `--barge-rms`, or `--no-barge-in` |
| Whisper `base` mishears numbers on a phone line ("34 December") | Low | The ticket dates come from the backend's rules, not the transcript. `--asr small` is slower and better |
| Venue Wi-Fi blocks device-to-device traffic | High | Use the phone's hotspot for both. Test it before the finals |
| Linphone offers encrypted audio and hangs up on our plain answer | Medium | Set media encryption to None in Linphone (it is a setting, and it cost an hour) |
| Anyone on the network can call the laptop: there is no login check | Medium | A trusted network only |
| Another Postgres on this Mac uses 5433 | Low | The database is on 5434 |

# Part 7: before the finals (14 Dec)

From the review of 14 Dec against the problem statement. Tasks: [todo.md](todo.md#part-7-before-the-finals).

## Decisions (Soumil, 14 Dec)

- **Keep the newer settings** (distressed weighting 0.7, lock on 3 of 5, pressure after 5 calm, warm-up). The locked test ran the 12 Dec settings, so every document says which settings a number belongs to, and the new ones as unmeasured.
- **One distressed second ends pressure for the rest of the call.** It does not lock or hand off, so it adds no handoffs. This changes `latch.py`.
- **Submit and demo `demo/soumil`.** The results come over as a document. They are reproduced from the commit that made them (on `langgraph-flow`), not from this branch: its scripts would run different rules and give different numbers.

## Order

```
50 latch ─> 51 Ava's deadlines ─┬─> 53 ethics note ─┐
52 play a take on Dev ──────────┼─> 54 results ─────┼─> 55 demo script and docs ─> 58 commit, push
                                └───────────────────┘
56 matched pair (needs 52, people)      57 calm calls counted (needs 50, people)
```

## Risks

| Risk | Impact | What we do |
|---|---|---|
| A calm voice misread as distressed for one second stops the firm tone for that call | Medium | Accepted: it errs towards the borrower. Say so if asked. Task 57 shows how often |
| The new settings were never measured, and the test set is used up | High | Disclosed, not re-run. Task 57 gives a small live count only |
| The team's matched pair reads the same both ways | High | Try it in task 56 before the slot. Fallback: the public matched-text numbers in RESULTS.md |
| No sound tagger weights on the demo Mac, so sigh help and crying are off | Low | Do not demonstrate them |

## Part 3: last changes before the final demo (15 Dec)

Asked for by Soumil after the 15 Dec code review: close the Wi-Fi exposure, do the matched pair, take small easy wins, simplify the new code, and leave `main` as the final demo. Tasks 59 to 65 in [todo.md](todo.md).

Order: the safety fixes go in first (they are built and tested), then each change on its own commit, then one check of the whole demo, then the push. Nothing here changes the latch rules, `CRY_CUT`, the model or any test-set number.

| Risk | Mitigation |
|---|---|
| A last-day change breaks the demo | Small commits, each revertable; full tests, build and a run of the screens before the push |
| The matched pair needs two people's voices and signed consent | Not something code can do: task 56 stays open for the team. Synthetic voices are not allowed (DEMO.md) |
| Binding to 127.0.0.1 cuts something off | The phone bridge talks to the backend directly and the mic only works on localhost anyway |

## Part 4: talking over Ava (15 Dec, branch `barge-in`)

Spec: [docs/SPEC-barge-in.md](../docs/SPEC-barge-in.md), approved by Soumil. Tasks 65 to 69 in [todo.md](todo.md).
Order: the counting rule and its effect (the risky part: it must only ever tighten), then the route and the phone,
then the two screens, then docs. Merge into `main` only after a rehearsal with headphones.

## Part 5: screen polish (15 Dec, frontend only)

Asked for by Soumil: better interactions and more colour, in the existing theme. No backend, latch, matrix or wording-of-rules change.

1. Shared: one colour per voice state everywhere, visible focus rings, hover, press and disabled states, a backend status dot.
2. Talk: a turn indicator with a call timer, meters for the voice reading, an empty state, a call report that keeps still while being read.
3. Tickets: counts that filter, search by name, arrow keys and Escape, a second click to close a ticket.
4. Chats, Matrix, Dev: state colours, avatars, an Undo on the Matrix strip.

Risk: a last-day change breaks the demo. Each screen is checked in the browser; a rehearsal on a real call is still needed.

## Part 6: fewer false handoffs (15 Dec)

Asked for by Soumil after 50 call tapes showed 20 of 28 should-keep calls handed off ([HOW_IT_WORKS.md](../docs/HOW_IT_WORKS.md) section 14). Only the latch's counting changes; no model, matrix table or prompt change.

Decisions:
- **Default:** a distressed second counts towards the lock only at 70% or more; an unsure second only if its top guess was distressed. Still 3 of 5.
- **Second approach, behind `LUCENT_NOTICE=1`:** today's 3 of 5 tells a person (the notice) and ends pressure; the lock needs 6 of the last 8, counted as above. Both are tested so the team can pick.
- One distressed reading still ends pressure for the call. Crying, poor audio, the 40 s tense rule and the button are unchanged.

Order: the counting rule (tasks 70), the notice in the latch and backend (71), the screens (72), both modes on the tapes (73), docs (74). Tasks in [todo.md](todo.md).

Risk: the demo's upset take must now read distressed at 70% or more; rehearse it. The 50 tapes chose these settings, so they are no longer an unseen test.
