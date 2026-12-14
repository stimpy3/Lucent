# Spec Delta: talking over Ava

Status: implemented on branch `barge-in` (15 Dec), not yet merged. Changes [SPEC-demo.md](SPEC-demo.md), which left "interrupting the agent" out.

## Objective

The borrower can talk over Ava and she stops and listens, as a person would. Doing it repeatedly is a sign of a call going badly, so it makes Ava gentler.

Decided by Soumil (15 Dec): headphones only in the browser; interruptions can only make Ava gentler; any sustained one counts; Talk, Chats and the phone call all do it.

## Current behaviour

- **Talk and Chats:** the microphone is ignored while Ava speaks ([use-dev-session.ts](../frontend/src/lib/dev/use-dev-session.ts)). Nothing the borrower says then is heard or analysed.
- **Phone:** the caller can already cut Ava off (200 ms of loud audio, [barge.py](../backend/phone/barge.py)), including during the opening notice. Nothing records it.

## New behaviour

### Stopping
- While Ava speaks an ordinary line, speech on the mic for **0.3 s** in a row stops her at once. The last 0.6 s is kept and sent, so the first word is not lost.
- **Never cut off:** the opening line (it carries the recording notice), the handoff line, and goodbye lines.
- After stopping she does not finish the old line. The borrower's turn is answered as usual.
- Audio is still **not analysed while Ava speaks** unless she was interrupted.
- Talk and Chats get a **"Talk over Ava"** switch, on by default, to turn off when there are no headphones.

### Counting
- A stop counts as one **talk-over** only if the turn that follows holds **1 s or more of speech**. A cough or a short "haan" may stop her, but does not count.
- The backend owns this rule. A screen or the phone only reports "she was cut off" (`POST /calls/{id}/interrupted`).
- Timing and loudness only. The words are never used.

### Effect on the decision
- **Two talk-overs within 60 s** of call time:
  - tone becomes **let them finish**: slower (0.85), lets them finish, no asking for money;
  - **pressure closes** until 60 calm speaking seconds after the latest talk-over, as after tension. The push is removed from `allowed`, not only from what is proposed.
- Talk-overs **never lock or hand off** a call, never change the voice scores, and never change the credibility score.
- A stronger tone from the voice (offer restructuring, a handoff) still wins.

### What is shown and kept
- Talk and Chats show the count and, once it applies, the reason.
- The Matrix screen lists the new tone and its rule.
- Saved calls get a "Talked over Ava" system line. No database change. No audio is saved.

## Success criteria

1. Speaking over an ordinary line on Talk, Chats and the phone stops Ava within about half a second.
2. The opening, handoff and goodbye lines play to the end whatever the mic hears.
3. A cut followed by less than 1 s of speech does not count.
4. After two counted talk-overs in 60 s, the next record's `allowed` has no push, and Ava's next line does not ask for money.
5. **For every input, adding talk-overs never allows anything that was not allowed without them**, and never latches a call. Tested.
6. With the switch off, or on a call with no talk-over, every record is the same as today.
7. Backend tests, typecheck and build pass.

## Commands

```bash
cd backend && .venv/bin/python -m pytest tests
```
```bash
cd frontend && npm run typecheck && npm run build
```

## Where it goes

| Part | File |
|---|---|
| Counting rule, effect, tone | `backend/lucent/matrix.py` |
| Speech seconds after a cut, records | `backend/lucent/pipeline.py`, `backend/api/sessions.py` |
| The new route | `backend/api/app.py` |
| Stop detector and pre-roll | `frontend/src/lib/dev/` (mic and session hook) |
| Screens | `TalkPage.tsx`, `LiveCall.tsx`, `TalkPanel.tsx` |
| Phone | `backend/phone/__main__.py` |
| Docs | ARCHITECTURE, DEMO, HOW_IT_WORKS, JUDGE_QA, EthicsNote |

Style as the code around it: small functions, named constants with a comment saying they are untuned, for example:

```python
TALK_OVERS = 2          # within TALK_OVER_S, before Ava eases off. Starting values, not tuned
TALK_OVER_S = 60
```

## Testing

- **Backend (pytest, stand-in model):** the counting rule, the effect, success criteria 3 to 6, and the phone reporting a cut.
- **Browser:** there is no frontend test runner, so the stop detector is a small pure function and is checked by hand: each line type, with the switch on and off, on the demo laptop with headphones.

## Boundaries (added to the demo spec's)

- **Always:** talk-overs may only make Ava gentler.
- **Ask first:** changing the latch rules, the thresholds above after rehearsal, adding a dependency.
- **Never:** use the words to detect or judge an interruption; touch `CRY_CUT`; report these thresholds as tested.

## Risks

| Risk | Handling |
|---|---|
| Today is the first day of the finals, and `main` is the demo | Build on a `barge-in` branch; merge only after a rehearsal |
| Ava's voice leaks from headphones into the mic and cuts herself off | Rehearse; the switch turns it off |
| The 0.3 s and loudness thresholds are wrong for the demo mic | Tune on the demo laptop, not on any test set |
| A cut lets in audio that reads "unsure", which counts towards a lock | Same as any turn today; check in rehearsal |
| An eager, calm borrower gets a gentler Ava | Accepted: it needs two, and costs only pressure |

## Out of scope (deferred)

- Laptop speakers (needs echo cancellation).
- Letting Ava resume a cut line.
- Telling a "haan" from a real interruption by sound.
- Interruptions by the collector or agent (conduct monitoring).

## Open questions

None blocking. The loudness threshold starts at the phone's level (about -31 dBFS) and needs one rehearsal on the demo mic.
