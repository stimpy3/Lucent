# Tasks: collections call desk, V1

Plan and rules: [plan.md](plan.md). Paths are under `frontend/`; `c/` means `src/components/`.
Done before planning: old `frontend-vite` demo moved to the Recycle Bin.

## Phase 1: foundation

- [x] **1. Put the frontend under git** (XS)
  - Accept: repo initialised; first commit holds source, specs and tasks, no `node_modules` or `.next`.
  - Verify: `git status` clean. Depends: none.
- [x] **2. Safety rules and tests** (M)
  - Accept: `applyGuard` matches `latch.py`: 2 bad of 3; red flag at once; unusable reading is bad;
    pressure only after 3 calm at 0.7+; requested handoff latches; nothing unlatches.
  - Verify: `npm test`. Depends: 1.
  - Files: `package.json`, `src/types/desk.ts`, `src/lib/guard.ts`, `tests/guard.test.ts`.
- [x] **3. States and shared primitives** (M)
  - Accept: five states with label, colour token, source (model or rule) and the evasive/cooperative mapping;
    `StateTag`, `Banner` in `ui/`.
  - Verify: typecheck; both console notice bars use `Banner` and look unchanged. Depends: 2.
  - Files: `src/lib/states.ts`, `c/ui/StateTag/`, `c/ui/Banner/`, `c/Transcript/TranscriptPanel.tsx`.
- [x] **4. Replay calls and store slice** (M)
  - Accept: six fictional borrowers and scripted calls (cooperative, angry then calm, distressed, resigned,
    sudden calm, withdrawn "haan ji"); `deskCalls` advances one record per second through the guard.
  - Verify: tests: distressed, resigned and sudden-calm calls latch; angry does not. Depends: 2.
  - Files: `src/data/replay-calls.ts`, `src/data/borrowers.ts` (new, beside the old `customers.ts`), `src/lib/sources/replay.ts`,
    `src/store/call-center-store.ts`, `c/layout/SimulationClock.tsx`.

### Checkpoint A
- [x] Tests, typecheck and build pass; the old screens still work.

## Phase 2: console and safety

- [x] **5. Call list on the new calls** (S)
  - Accept: shows `StateTag`, latched marker, "scripted" tag; filters All, Needs human, With staff.
  - Accept: a "Replay again" control restarts a finished scripted call (they run about 30 to 40 s).
  - Verify: browser; latched calls sort first. Depends: 3, 4.
  - Files: `c/CallList/CallList.tsx`, `c/CallList/CallListItem.tsx`.
- [x] **6. Transcript and header** (M)
  - Accept: scripted transcript marked "never an input"; consent notice; blocked bot requests shown;
    borrower name not truncated at 1280 wide.
  - Verify: browser at 1280 × 800. Depends: 5.
  - Files: `c/Transcript/TranscriptPanel.tsx`, `TranscriptHeader.tsx`, `TranscriptMessages.tsx`, `TranscriptLine.tsx`.
- [x] **7. Actions and latch banner** (S)
  - Accept: six actions always listed; current highlighted; disallowed greyed with the reason; banner
    names the second it latched.
  - Verify: browser on a distressed call. Depends: 6.
  - Files: `c/Insights/ActionCard.tsx` (new), `c/Insights/InsightsPanel.tsx`, `c/Transcript/TranscriptPanel.tsx`.
- [x] **8. Handoff alert** (M)
  - Accept: opens on latch; "Take the call" or "Send to" only; later latches queue; the corner variant and
    its setting are removed.
  - Verify: browser with two latched calls. Depends: 7.
  - Files: `c/Handoff/use-handoff.ts`, `HandoffModal.tsx`, `HandoffAlert.tsx`, `HandoffCorner.tsx` (delete), store.
- [x] **9. After joining a call** (M)
  - Accept: no "Hand back to Ava" once latched; guidance never changes allowed actions; latched
    suggestions hold no payment ask.
  - Verify: test for suggestion filtering; browser. Depends: 8.
  - Files: `c/AssistPanel/AssistPanel.tsx`, `WrapUpBar.tsx`, `src/data/desk-suggestions.ts`, store.
  - Note: "Leave open · follow up" is off the console until task 16 adds promise capture.

### Checkpoint B: safety
- [x] No control reopens a latch. Tests and build pass. **Review with you before Phase 3.**

## Phase 3: live console

- [x] **10. State card and charts** (M)
  - Accept: state and confidence; arousal/valence on −1 to +1 and state probabilities, with silence gaps
    and latch shading; message when arousal is null.
  - Verify: browser; updates each second. Depends: 7.
  - Files: `c/ui/LineChart/`, `c/Insights/StateCard.tsx`, `AffectCard.tsx`, `InsightsPanel.tsx`.
- [x] **11. Turns and speed** (S)
  - Accept: one row per turn; last, median, p95 against 500 ms; "not measured" on replay.
  - Verify: unit test for the percentiles; browser. Depends: 10.
  - Files: `c/Insights/TurnsCard.tsx`, `LatencyCard.tsx`, `InsightsPanel.tsx`, `src/lib/latency.ts`.
- [x] **12. Network graphic** (S, done early so the console never lost it)
  - Accept: voice-only inputs; three model outputs with two rule badges; captioned as an illustration;
    no "Voice + text", "Lexical" or "Interrupts".
  - Verify: browser; no hydration warning in the console. Depends: 10.
  - Files: `c/Insights/network-model.ts`, `EmotionNetwork.tsx`, `NetworkCard.tsx` (from `EmotionCard.tsx`);
    delete `EmotionBars.tsx`.
- [x] **13. Live data source** (M)
  - Accept: events reach the page within 1 s; "Live line" appears; server off shows "Backend not running";
    a dropped connection shows hand off and no pressure actions.
  - Verify: tests for `applyRecord` including the drop; browser with and without the server. Depends: 11.
  - Files: `src/app/api/lucent/[...path]/route.ts`, `src/lib/sources/live.ts`, store, `tests/live.test.ts`.
- [ ] **14. Live controls** (M)
  - Accept: Start and Stop; audio player in file mode with a credit line; engine, device and `m` shown.
  - Verify: `lucent_demo.py --mic` and `--file`: readings within 2 s. Depends: 13.
  - Files: `c/Transcript/LiveControls.tsx`, `TurnTimeline.tsx`, `TranscriptPanel.tsx`, `README.md`.
  - Status: built and checked against a stand-in server only. Not yet run against `lucent_demo.py`
    (no Python environment on this machine), and `AUDIO_CREDIT` is still empty.
- [x] **15. Matched pair** (S)
  - Accept: two takes of the same words side by side; one continues, one latches; marked scripted.
  - Verify: browser. Depends: 10.
  - Files: `c/Insights/MatchedPair.tsx`, `c/Transcript/TranscriptPanel.tsx`.

### Checkpoint C: demo requirements
- [ ] Affect track, alerts and action update live; matched pair works; build passes. **Review with you.**

**Short route if stopping here:** hide the Home, Open tickets and Customer account tabs, delete the old
call code (task 21), then add the ethics note (task 23).

## Phase 4: collections screens

- [x] **16. Promise-to-pay data and capture** (M)
  - Accept: amount, due date, state when said, status; latched or resigned gives "needs human";
    credibility "not attempted".
  - Verify: tests for the status rule; capture on a replay call. Depends: 9.
  - Files: `src/types/desk.ts`, `src/data/promises.ts`, `src/lib/promises.ts`,
    `c/FollowUpDialog/FollowUpForm.tsx`, store.
- [x] **17. Promises list** (M)
  - Accept: table, board and summary by status, filters in the URL; nav tab reads "Promises".
  - Verify: browser; reload keeps filters. Depends: 16.
  - Files: `c/Tickets/TicketTable.tsx`, `TicketBoard.tsx`, `GroupSummary.tsx`, `TicketsToolbar.tsx`,
    `use-ticket-filters.ts`.
- [x] **18. Promise detail** (S)
  - Accept: state at capture, transcript excerpt, mark kept or broken; uses `FieldList`.
  - Verify: browser. Depends: 17.
  - Files: `c/Tickets/TicketDetail.tsx`, `TicketsView.tsx`, `c/ui/FieldList/`, `c/layout/Header/NavTabs.tsx`.
- [x] **19. Borrower page** (M)
  - Accept: loans and overdue, restructuring options, promises, state history, vulnerability flag, consent;
    no pressure option for a vulnerable borrower; rupees only.
  - Verify: browser for a calm and a latched borrower. Depends: 18.
  - Files: `c/Account/AccountView.tsx`, `AccountHeader.tsx`, `ContactHistoryCard.tsx`, `TransactionsCard.tsx`, `c/ui/Chip/`.
- [x] **20. Home** (M)
  - Accept: live calls with state and latch, needs-human count, promises due, calls by state; unavoidable
    sample figures marked "sample".
  - Verify: browser; counts agree with the console. Depends: 19.
  - Files: `c/Home/KpiGrid.tsx`, `LiveCallRow.tsx`, `Greeting.tsx`, `HandoffReasonsCard.tsx`, `src/data/team.ts`.
- [x] **21. Remove the old code** (M)
  - Accept: no old emotions, escalation index, bank-support content or header search box; `deskCalls` is
    the only call list.
  - Verify: search for `anxiety|escalation|mortgage|wire` finds nothing relevant; build. Depends: 20.
  - Files: deletions (`lib/simulation.ts`, `lib/emotions.ts`, `data/call-scripts.ts`, `ui/Meter` threshold),
    store, `types/index.ts`, `Header.tsx`.

### Checkpoint D
- [x] Every page is about collections. Tests and build pass.

## Phase 5: extras

- [x] **22. Collector tone flag** (S)
  - Accept: pressuring take flags on console and Home; same words said respectfully do not; marked scripted.
  - Verify: browser. Depends: 20.
- [x] **23. Ethics and fairness note** (S)
  - Accept: one click from the console header; covers the points in the spec; no accuracy figures.
  - Verify: read against the app's behaviour. Depends: 21.

### Final checkpoint
- [x] Every success criterion in `spec/` checked in the browser at 1280 × 800, and any miss reported.
  - Checked 10 Dec. Miss: live-console 2 (`lucent_demo.py --mic` readings within 2 s) is not run: no Python here.
