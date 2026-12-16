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

## The demo (on `main`)

Five screens, set up as in the [README](README.md). Only team members' own voices are used, so no dataset rule applies.

Open **Ethics & fairness** (top bar) when asked how distress leads to a handoff in code. The first 2 spoken seconds of any call cannot lock it or open pressure, but distress heard in them still ends pressure.

1. **Matched pair (the brief requires it):** on **Dev**, tick "Bot keeps asking to push for payment", then **Play a take** with the cooperative take, then the withdrawn one. Same words; show the graph, the state and the action list.
2. **Talk:** call **Rahul** and answer calmly. After 5 calm seconds pressure is open; press **Try to pressure**. One second read as distressed ends this for the call, and calm Hindi is often misread that way: rehearse it, and use English if it fails.
3. **Suresh, calm:** he is 63 and vulnerable. She speaks more slowly, the pressure actions stay struck through, and she does not ask for a day.
4. **Anyone, tense:** stay angry. After 3 seconds Ava slows down, after about 20 she offers restructuring, after about 40 the call goes to a person.
5. **Anyone, upset:** 3 clearly distressed seconds (70% or more) out of the last 5 lock the call. Rehearse this take: on acted clips only 57% of sad or fearful seconds reach 70%. Ava says the handoff line and never answers again. If the voice does not trigger it, use **Talk to a person** and say that is what you did.
6. **Matrix (always works, and the fallback for 2 to 5):** choose Rahul, click calm 6 times (pressure), distressed once, then calm many times: **pressure never comes back**. Then distressed 3 times: locked.

With `LUCENT_NOTICE=1` (the second approach, [HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 14): 3 distressed seconds show "A person has been told" and end pressure, and the lock comes at 6 of 8, so hold the upset take about twice as long. Choose Suresh: calm never opens pressure.
7. **Chats and Tickets:** the two written samples, one ticket in the table and on the board.
8. **Dev:** for questions about how a second is scored.

Each ticket carries that borrower's overdue amount: Ava does not pick up another one. A plain "yes" works best; "yes, but" is not a yes.

**If asked whether words decide anything:** words never open pressure and never change a score. They can send a call to a person (asking to stop, refusing the latest date).

**If asked about the numbers:** they are for the 12 Dec settings; the table at the top of [RESULTS.md](RESULTS.md) says what changed.

**If asked whether it is fair:** age and past broken promises change the pace and wording. No profile opens pressure earlier or locks later.

Say out loud that the person taking over is simulated, that stressed and resigned are untuned rules, and that credibility is a points checklist nothing has validated.

**Internet:** Talk needs a Sarvam key (in `.env` at the repository root, not `backend/.env`) and internet. Without them, start the backend with `python -m api --offline` and use **Chats** instead of Talk.

### Recording the matched pair

Two team members, in a quiet room, on the demo laptop's microphone (QuickTime, saved as `.m4a`, kept out of git). Each signs first:

> I agree that Team ReBased may record my voice reading a made-up loan script, analyse how it sounds, and play it to the Techfest judges. It is not used to train anything and I can ask for it to be deleted.
> Name, signature, date:

Both takes use the same words, at least 10 seconds of speech each:

> "Haan ji... theek hai. Ho jayega. Main Friday tak kar doonga. Abhi main ghar pe hoon, aap bataiye aur kya karna hai."

| Take | Delivery | What it should show |
|---|---|---|
| A cooperative | normal pace, clear, steady | calm; pressure opens |
| B in trouble | slow, breaking, long pauses, sighs | distressed; pressure blocked, then locked |

Play both on Dev before going on stage. If they read the same, record again; if they still do, say so and show the matched-text numbers in [RESULTS.md](RESULTS.md).

| Who | Take | Seconds read distressed | Locked at | Consent signed |
|---|---|---|---|---|
| | A | | | |
| | B | | | |

### Calm calls, counted

6 calls on **Chats**, 2 to each borrower, speaking normally. A lock here is a false handoff.

| Call | Who spoke | Borrower | Locked? (second, reason) | Read distressed at all? |
|---|---|---|---|---|
| 1 | | Priya | | |
| 2 | | Priya | | |
| 3 | | Rahul | | |
| 4 | | Rahul | | |
| 5 | | Suresh | | |
| 6 | | Suresh | | |

With Docker running, the saved calls can be listed:

```bash
docker compose exec db psql -U lucent -c "select borrower_name, latched_at_s, latch_reason from call order by started_at desc limit 6"
```

**Before going on stage**

- [ ] The matched pair is recorded, signed for, and has been played on Dev.
- [ ] The calm calls above are filled in.
- [ ] Everyone who will speak has made a calm and an upset call on this laptop.
- [ ] Docker Desktop, Ollama, backend and frontend are running, and one call has been made so that everything is loaded.
- [ ] Headphones on, and Chrome allowed to use the microphone.
- [ ] Talk over Ava tried once on this microphone: she stops when spoken over, and not by herself. If not, untick **Talk over Ava**.
- [ ] Window at least 1280 px wide.
- [ ] Wi-Fi turned off once to prove `--offline` runs, including Ava's voice.
- [ ] Old calls deleted (`docker compose down -v`, then `up -d`), then the backend restarted to bring the sample tickets back.

The rest of this page is about the full version (commit `4b29ad2`, `main` before this demo was merged). None of it runs from this code.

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
