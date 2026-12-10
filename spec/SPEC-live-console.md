# Spec: live-console, V1

Shared rules: [capability-map.md](capability-map.md). Depends on `call-contract`, `safety-handoff`.

## Objective
Meet the demo requirement: the affect track, alerts and recommended action update in real time.

## Layout (the existing three columns)

| Column | Content |
|---|---|
| Left | Call list: current state, latched marker, "scripted" or "live" tag. Filters: All, Needs human, With staff |
| Centre | Header, latch banner, Start/Stop (live), audio player (file mode), transcript (replay) or turn timeline (live), matched-pair view |
| Right | State now + confidence; arousal/valence chart; state-probability chart; actions; network graphic; update time; borrower card |

## Behaviour
- **Affect chart:** arousal and valence on a fixed −1 to +1 axis against seconds. Gaps for silence. Shaded
  from the second of the latch. With no arousal/valence, say "this engine gives no arousal or valence".
- **State per turn:** one row per finished turn: start, end, state, confidence.
- **Updates:** once per second (replay tick 1000 ms, replacing 1400 ms).
- **Latency:** last, median and 95th percentile of `ms`, against "under 500 ms". Live only. Replay shows
  "not measured".
- **Engine line:** engine name, CPU or GPU, and `m`, from the `start` message.
- **Audio:** in file mode the player starts with Start. Mode is detected from whether `/audio` exists.
  A dataset credit line is shown under the player.
- **Matched pair:** two replay takes of "Haan ji... theek hai. Ho jayega." side by side, cooperative and
  withdrawn: same words, different state, action and track. Marked as scripted, with a note that the real
  audio pair is played through live file mode.
- **Network graphic:** kept. Inputs are voice measures only (pitch change, loudness, loudness variation,
  speech rate, pauses, voice quality); "Lexical −" and "Interrupts" go. Outputs are the 3 model states,
  with stressed and resigned shown beside them as rules. Caption: "Illustration, not the model's live
  weights". The "Voice + text" caption is removed.

## Success criteria
1. On a replay call the chart, state, action and alert change at least once per second without reload.
2. With `lucent_demo.py --mic` running, speaking produces readings on the Live line within 2 s.
3. The matched pair shows the same words with different outcomes, one of which latches.
4. No text on screen says or implies that words are an input.
5. Usable at 1280 × 800 without clipped controls or a truncated borrower name.
