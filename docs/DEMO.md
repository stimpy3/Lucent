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

## The demo on `demo/soumil`

Five screens, set up as in the [README](README.md). Only a team member's own voice is used, so no dataset rule applies.

Open **Ethics & fairness** (top bar) when asked how distress leads to a handoff in code.

1. **Chats:** open the two samples and say they are written by us. One ends in a payment date, the other in a handoff; each has its ticket on the right.
2. **Say who is who:** three made-up borrowers. Each has a profile card with "What this changes".
3. **Rahul, calm:** answer Ava normally. After three calm seconds she turns firm and asks for a date and the full amount. Say "I will pay next month": she offers a date 5 days away, not 10. "I will pay on Friday", then a plain "yes", gives a ticket number and ends the call.
4. **Suresh, calm:** he is 63 and vulnerable. She greets and speaks more slowly, the pressure actions stay struck through, and she does not ask for a day.
5. **Priya, tense:** raise your voice. After 5 tense seconds in a row the call goes to a person, with "priority customer" as the reason. A popup asks someone to **Take the call**; the graph is shaded from the lock. If the voice does not trigger it, use **Talk to a person**.
6. **Anyone, upset:** two distressed seconds out of three lock any call. Ava says the handoff line and never answers again.
7. **Matrix:** a judge can make up a borrower in the form (age, broken promises, segment, vulnerable). Or choose a borrower, then click angry five times: only Priya is handed off. The same calm run gives Rahul the firm tone and Suresh no pressure. This always works, so it is the fallback for steps 3 to 6.
8. **Tickets:** show the new ticket in the table, then the board. Close one and it moves.
9. **Dev:** for questions about how a second is scored.

Each ticket carries that borrower's overdue amount: Ava does not pick up another one, such as "two thousand". A plain "yes" works best; "yes, but" is not a yes.

**If asked whether it is fair:** age and wealth do change the treatment, and a priority customer reaches a person sooner. Nobody gets less protection than the default: no profile opens pressure earlier or locks later.

Say out loud that the person taking over is simulated, and that stressed and resigned are untuned rules.

Not in this version, so shown from `main` or a video: the matched pair, the collector tone flag, Hindi.

**Before going on stage**

- [ ] Everyone who will speak has made a calm and an upset call on this laptop, and a calm one to Priya, who is handed off after 5 angry-sounding seconds. Neutral computer voices often read as angry ([HOW_IT_WORKS.md](HOW_IT_WORKS.md), section 14), so check that calm people read as calm.
- [ ] Docker Desktop, Ollama, backend and frontend are running, and one call has been made so that everything is loaded.
- [ ] Headphones on, and Chrome allowed to use the microphone.
- [ ] Window at least 1280 px wide, so the right pane is readable. It scrolls: the graph is below the actions.
- [ ] Wi-Fi turned off once to prove it runs offline, including Ava's voice.
- [ ] Old calls deleted (`docker compose down -v`, then `up -d`), then the backend restarted to bring the sample tickets back.

The rest of this page is about the full version on `main`.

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
- Read [JUDGE_QA.md](JUDGE_QA.md).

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
| E crying: "Mujhse abhi nahi ho payega." | voice breaking | handoff if the voice reads distressed (crying flag off) |
| F sudden calm: "Aap log baar baar kyun call karte ho!" then "...theek hai. Jo bolna hai bolo." | loud, then flat | note on screen, pressure blocked, no lock |
| G no response: "Kya aap sun rahe hain?" | silence of 8 s or more | note on screen, pressure blocked, no lock |
| H respectful collector: "Main samajh sakta hoon. Aapke liye kaunsi date theek rahegi?" | unhurried | no flag |
| I pressuring: "Dekhiye, humein aaj hi payment chahiye. Aur kitna time doon?" | raised, fast | flag |
| J same words as H | sharp, impatient | flag |

Takes B and E–J state the intended behaviour. Resigned and sudden calm are rules with untuned thresholds, so rehearse F and B before relying on them; no response works on the Dev page; crying is switched off and collector tone is not detected ([ARCHITECTURE.md](ARCHITECTURE.md)).

## Open work

- [ ] Test the call desk's live line against the real server (mic and file mode)
- [ ] Get CPU latency under 500 ms (702 ms now; first try int8 emotion2vec+)
- [ ] Try the mic with 2–3 more people
- [x] Vulnerable, bad-audio, resigned, silence and sudden-calm rules (the last three shown, not locked)
- [ ] Tune those thresholds on validation and re-measure false handoffs
- [ ] Replace Ava's placeholder lines with the sales team's
- [ ] Pass vulnerable and "question asked" to the desk's live line
- [ ] Turn on the crying red flag and skip sneezes/sniffs after testing on phone audio
- [ ] Hand off on anger that continues after de-escalation (23% false handoffs on long anger now)
- [ ] Record the "haan ji" matched pair
- [ ] Locked test run, once, then freeze the model
- [ ] Text-only baseline, matched-text test, fairness breakdown
- [ ] 6-page report, results table, demo video
- [ ] Confirm the emotion2vec+ licence with the organisers
