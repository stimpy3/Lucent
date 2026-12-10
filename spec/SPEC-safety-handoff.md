# Spec: safety-handoff, V1

Shared rules: [capability-map.md](capability-map.md). Depends on `call-contract`.

## Objective
Make "distress means a human, and never more pressure" true and visible. This fixes the contradictions.

## Behaviour

| Today | Becomes |
|---|---|
| Handoff when `0.6·anger + 0.4·frustration ≥ 0.75` | Handoff when the record says `latched` |
| "Let Ava continue" dismisses the alert for good | Removed. Choices are "Take the call" or "Send to <colleague>" |
| "Hand back to Ava" after joining | Hidden once latched |
| Angry callers are handed off | Anger alone: slow down, pressure blocked, no handoff |
| Reason text built from the score | The backend's `reason`, in plain words, with the second it fired |

- All six actions are always listed. The current one is highlighted; disallowed ones are greyed and struck
  through, with the reason ("locked: distress detected at 42 s").
- A latched call carries a permanent banner on the console and a marker in the call list and on Home.
- A caller asking for a person also latches (backend: a requested handoff closes the latch).
- If the live connection drops mid-call, the live call shows "hand off" and no pressure actions.
- Replay bot lines that apply pressure are *requests*. A blocked request shows as "blocked" in the
  transcript.
- Guidance typed to Ava is a note only; it never changes which actions are allowed.
- Suggested lines for a latched call contain no payment ask.
- Several latched calls queue their alerts; none is silently skipped.

## Success criteria
1. No control anywhere reopens a latched call or re-enables pressure.
2. A test feeds calm readings after a latch and the call stays latched with only "hand off" allowed.
3. A replay call with a quiet, resigned borrower and no anger hands off.
4. A replay call with anger only does not hand off, and shows pressure actions greyed.
