# Demo

Finals 15–18 Dec 2026: 20 minutes of presentation and live demo, 5 minutes of Q&A.

## What may be played

Read this before building, recording or presenting anything.

- **Never play** BhavVani, OMG-Emotion, EmoTa or Nonspeech7k audio, in the demo, video or slides. The server refuses files from those folders.
- **May play, with the dataset and authors on screen:** MaSERC, SUBESCO, Indian Emotional Speech Corpus.
- **Basis (Hindi):** excerpts of at most 30 s each and 5 min in total, credit "Basis Global Emotions (Basis AI)", never identify the speaker.
- **Avoid** RAVDESS, CREMA-D, Svarah and Rasa; credit them if one is needed.
- **Team recordings** (the "haan ji" takes below): demo only, with written consent.
- No synthetic voices for the matched pair (Ava's synthetic lines are the agent, not the borrower; say they are synthetic).

## What the brief requires

- At least one call played or streamed, including one matched-text pair (same words, two emotions).
- Affect track, alerts and recommended action updating live.
- An ethics and fairness note on how distress leads to handoff in code (button in the console header).
- Submissions: repo with README, technical report (6 pages at most), results table with one row per metric ("not attempted" where skipped), demo video of at most 3 minutes.

## Demo story

1. A calm call proceeds; pressure actions become available.
2. The borrower says "haan ji" in a withdrawn voice, next to a cooperative "haan ji".
3. Distress alert with its reason.
4. Pressure actions grey out and the call is handed to a person.
5. The collector tone flag marks an aggressive line (scripted).

## Before going on stage

- Runs offline on a laptop; assume no internet.
- Models downloaded in advance.
- `AUDIO_CREDIT` set in `frontend/src/config.ts`.
- Backup video on two devices.
- Consent forms for every recorded voice.
- Read [QA.md](QA.md).

## Call scripts

All names and amounts are fictional. Never train on these or claim accuracy from them. Record borrower and collector separately, and start each borrower take with 20 s of calm talk:

> "Haan, boliye. Main ghar pe hi hoon. Aaj subah thoda kaam tha, ab free hoon. Aap bataiye, kis baare mein call kiya hai?"

**Matched pair.** Collector: "Sir/Madam, aapki paanch hazaar ki EMI pending hai. Friday tak payment ho jayegi?"
Borrower: "Haan ji... theek hai. Ho jayega." (English take: "Yes... okay. It will be done.")

| Take | Delivery | Expected |
|---|---|---|
| A cooperative | normal pace, quick reply | continue |
| B withdrawn | long pause, slow, quiet, flat, sigh | handoff |
| C tired (control) | slow, yawning, relaxed | no alert |
| D distracted (control) | late replies, "ek second" | no alert |
| E crying: "Mujhse abhi nahi ho payega." | voice breaking | handoff if the voice reads distressed or crying is heard |
| F sudden calm: "Aap log baar baar kyun call karte ho!" then "...theek hai. Jo bolna hai bolo." | loud, then flat | note on screen, pressure blocked, no lock |
| G no response: "Kya aap sun rahe hain?" | silence of 8 s or more | note on screen, pressure blocked, no lock |
| H respectful collector: "Main samajh sakta hoon. Aapke liye kaunsi date theek rahegi?" | unhurried | no flag |
| I pressuring: "Dekhiye, humein aaj hi payment chahiye. Aur kitna time doon?" | raised, fast | flag |
| J same words as H | sharp, impatient | flag |

Takes B and E–J state the intended behaviour. Resigned and sudden calm are rules with untuned thresholds, so rehearse F and B before relying on them; no response works on the Dev page; crying hands off through the add-on and collector tone is not detected ([ARCHITECTURE.md](ARCHITECTURE.md)).

## Open work

- [ ] Test the call desk's live line against the real server (mic and file mode)
- [ ] Get CPU latency under 500 ms (702 ms now; first try int8 emotion2vec+)
- [ ] Try the mic with 2–3 more people
- [x] Vulnerable, bad-audio, resigned, silence and sudden-calm rules (the last three shown, not locked; stressed and resigned change no action)
- [ ] Tune those thresholds on validation and re-measure false handoffs
- [ ] Replace Ava's placeholder lines with the sales team's
- [ ] Pass vulnerable and "question asked" to the desk's live line
- [x] Crying hands off (13 Dec, crying add-on)
- [ ] Skip sneezes/sniffs after testing on phone audio
- [ ] Hand off on anger that continues after de-escalation (23% false handoffs on long anger now)
- [ ] Record the "haan ji" matched pair
- [ ] Locked test run, once, then freeze the model
- [ ] Text-only baseline, matched-text test, fairness breakdown
- [ ] 6-page report, results table, demo video
- [ ] Confirm the emotion2vec+ licence with the organisers
