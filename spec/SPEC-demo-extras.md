# Spec: demo-extras, V1

Shared rules: [capability-map.md](capability-map.md). Depends on `live-console`.

## Objective
Show the agent-conduct stretch goal and the required ethics and fairness note.

## Collector tone flag (scripted)
After a person joins a replay call, lines by the collector can carry a tone: respectful or pressuring.
A pressuring tone raises a visible flag on the call and on Home. Marked "scripted: not detected by a model".
The same words said respectfully raise no flag. It never changes the latch.

## Ethics and fairness note
A panel opened from the console header, in plain language:
- Every action passes through one gate; once distress latches, only handoff is allowed.
- States are estimates from the sound of the voice, not proof of what someone feels.
- Which states are model outputs and which are rules; how evasive and cooperative were merged.
- Consent, and emotion being sensitive data under the DPDP Act, 2023.
- Known limits: calm-sounding distress can be missed; acted training data; per-person differences.

It states no accuracy or fairness figure; those belong in the report.

## Success criteria
1. A pressuring and a respectful take of one line show different flags.
2. The note is reachable in one click during a call and matches the behaviour of the app.
