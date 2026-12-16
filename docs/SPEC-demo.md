# Spec: Lucent minimal demo (V1, branch `demo/soumil`)

**Note (15 Dec):** this spec is the record of what was planned and built, now merged into `main`. The decision matrix below is kept up to date; elsewhere, where a number differs, [ARCHITECTURE.md](ARCHITECTURE.md) is current (m = 0.7, 6 s baseline, telephone-line step off, HNI rules off).

**Note (14 Dec):** where this file says `main`, it means the full version (commit `4b29ad2`, `main` before this demo was merged).

Status: **built 13 Dec** (approved the same day); see [Results](#results). Tasks: [tasks/plan.md](../tasks/plan.md).

A cut-down version of the product on `main`. `main` keeps everything removed here, so parts can be brought back one at a time.

References, used as guides and not as hard rules: the "Lucent database, minimal" artifact (11 Dec) and `lucent_flow.pdf` (sales handbook and handoff flow).

## Objective

Show one thing working end to end: an AI agent on a debt-collection call hears **how** the borrower sounds, changes its tone, and hands the call to a person when it hears distress.

Users: the team while developing, then the judges. It runs on one laptop, for one person, with no login.

```
borrower's voice ─┬─> emotion2vec+ large ─> our GRU ─> 5 state scores ─> decision matrix ─┬─> hand off
                  │                                                                       └─> tone ──┐
                  └─> Whisper ─> words ────────────────────────────> Ollama model <───────────────────┘
                                                                          └─> reply, spoken by the browser
```

The words go only to the reply model and the [tickets](#tickets). They never reach the scores or the matrix.

## Screens

| Route | Screen | What it does |
|---|---|---|
| `/` | **Chats** | Three chats on the left, the open one on the right. Two are fixed mock chats, labelled "sample": one calm call, one that was handed off. The third has **Start talking live** |
| `/talk` | **Talk** | Plain conversation to check mic, Whisper, Ollama and speech. Tap to speak, tap to send. No emotion, no matrix, nothing saved |
| `/matrix` | **Matrix** | The matrix as a table, plus a try-it strip: click states second by second and see the tone, action and lock the real code returns |
| `/dev` | **Dev** | Kept: every pipeline stage, live from the mic. The agent-voice panel goes, because its pre-recorded lines go |

A small top bar links the four. Plain layout, existing colours and UI parts, no new design work.

### The live call

1. **Start talking live** opens the mic. The agent says a fixed greeting that includes "This call is assisted by AI".
2. The borrower talks. Each second, the right pane updates the five state scores, arousal and valence, tone, action and reason.
3. After one quiet second the agent replies: the words and the current tone go to Ollama, and the browser speaks the answer at that tone's speed. The mic is ignored while the agent speaks, as today.
4. When the matrix says hand off, the agent stops mid-sentence, says the fixed handoff line, and the model is not called again. The chat shows "Locked to a person at MM:SS", with the reason.
5. A **Talk to a person** button hands off at once. If the backend connection drops, the chat also shows a handoff.

The person taking over is simulated: the demo ends at the banner.

## Decision matrix

The numbers are the ones in `latch.py`, `policy.py`, `brief_states.py` and `flags.py` today (changed since the first version: pressure opens after 5 calm seconds, not 3, and the lock needs 3 bad of 5, not 2 of 3). The first 2 spoken seconds cannot lock the call or open pressure, but a distressed reading in them still ends pressure.

**Tone changes**

| Voice | Action | Tone given to the agent | Speed |
|---|---|---|---|
| Calm | continue | warm, normal | 1.0 |
| Calm at 0.70 or more for 5 s in a row, no flag, not cooling down, no distressed second earlier in the call | push for payment today | more persistent: politely ask for a date and amount | 1.1 |
| Stressed | slow down and empathise | slower, reassuring, one question at a time | 0.85 |
| Angry | slow down and empathise | slower, apologetic, let them finish | 0.85 |
| Resigned | slow down and empathise | slowest, gentle, no request for money | 0.8 |
| One distressed or unsure second (three clearly distressed in five hand off) | slow down and empathise | slower, reassuring, no request for money | 0.85 |
| Any of those three for 20 speaking seconds | offer restructuring | apologetic, offer a later date or smaller instalments | 0.85 |
| Calm again, under 10 s | stay on the tense row | same as before | same |
| Calm again, next 60 calm s | continue | warm, no persistence | 1.0 |
| Silent 8 s after Ava speaks, or sudden quiet after anger | no pressure, shown on screen | gentle check-in | 0.85 |

**Handoff** (locks for the rest of the call)

| Trigger | Rule |
|---|---|
| Distressed or unsure | 3 of the last 5 speaking seconds distressed at 0.7 or more. Unsure (under 0.5) counts only if distressed was the best guess (15 Dec). `LUCENT_NOTICE=1`: tell a person at 3 of 5, hand off at 6 of 8 |
| Tense for long | Angry, stressed or resigned for 40 speaking seconds without calming down |
| Latest date refused, or asking to stop | Sarvam Ava only |
| Unusable audio | 10 poor seconds in a row |
| Crying | 2 speaking seconds in a row. Works only if the tagger and crying add-on files are present; the screen says when it is off |
| Asked for | The **Talk to a person** button |
| Error in the guard, or a dropped connection | Fails towards a person |

- `latch.py` and `policy.py` stay as they are and still make every decision. `matrix.py` only turns their result into a tone and a speed. Live calls and the Matrix screen run through the same class in it.
- Poor audio drops the persistent tone at once.
- "Warn about consequences" is never requested in this version.

**Changed from the PDF, because you asked for no transcript in the decision:**

- Saying "let me talk to a manager" or "stop calling" no longer hands off. The button replaces it.
- A borrower who calmly says "I can't pay" can still get the persistent tone. The model is told not to push after that, but that is an instruction, not a guarantee.

## Tickets

Built 13 Dec, tasks 15 to 22.

Every call ends in a ticket: a new one, or an update to the borrower's open ticket of the same type. Ava closes as many calls as she can herself by agreeing a ticket, instead of handing off.

**The safety rule does not move.** Tickets come from what the borrower **says**. The handoff still comes only from how they **sound**, and it always wins: once a call is locked, Ava agrees no ticket, and the call gets a "handed off" ticket for a person. Fewer handoffs must come from better conversations, never from a looser latch.

### Types

| Type | The borrower says | Close by (our choice, not a rule) | Next step |
|---|---|---|---|
| Pay by date | "I'll pay on Friday" | the end of that day | check the payment |
| Call back | "I'm driving, call me in 30 minutes" | the time they gave, or tomorrow 11:00 | Ava calls |
| Call from a person | "Let me talk to someone" | tomorrow 19:00 | a person calls |
| Extension | "Can I have ten more days?" | 2 days, for our answer | a person decides |
| Smaller instalments | "I lost my job", "can I pay in parts?" | 2 days, for our answer | a person decides |
| Already paid | "I paid last week" | 2 days | check the records |
| Dispute or complaint | "This amount is wrong" | 7 days | a person investigates |
| Wrong person | "Wrong number" | 2 days | fix the contact details |
| Refused | "I won't pay" | 7 days | a person decides |
| Handed off | set by the latch, the button or a failure | today 19:00 | a person takes over |
| No outcome | the call ended without any of these | tomorrow 11:00 | Ava calls |

- **Ava never grants anything.** An extension or smaller instalments is "requested", with a date for the answer.
- **A ticket needs a person** if a person must act, or if the voice was distressed, resigned or flagged when it was agreed. This is the old promises rule from `main`.
- **Callback hours:** the times we pick fall between 08:00 and 19:00. A time the borrower asks for is kept even outside them. RBI's final direction for commercial banks (6 Aug 2026, in force 1 Jan 2027) allows contact only from 08:00 to 19:00 unless the borrower expressly asks ([RBI/2026-27/223](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665), para 454Y).
- **Sources:** no standard list of call outcomes was found. Promise (date and amount), dispute, and follow-up action with a date are recorded by [Oracle Receivables](https://docs.oracle.com/cd/A60725_05/html/comnls/us/ar/collec08.htm); the rest comes from your examples, our handbook PDF and `dialog.py` on `main`.

### How Ava closes a call

1. After each thing the borrower says, the reply model also sorts it into a type and copies any words for a day or time. Code turns those into a date.
2. If there is a type and everything it needs, Ava reads it back with a fixed line: "You will pay 5,000 rupees by Friday 18 December. Shall I note that?" If only the day is missing, she asks for it.
3. On a plain yes straight after the read-back, the ticket is saved, Ava says its number and goodbye, and the call ends. On a no, she says it was not noted and asks what would suit. On another day, she reads that back. On anything else, the conversation goes on.
4. However a call ends, it leaves a ticket: handoff, **End call**, or no answer to two check-ins.
5. The next call's greeting mentions the ticket they agreed to last, if it is still open.

A handoff always gets its own ticket, so in the rare case that one comes just after a yes, the call leaves two.

A try on 13 Dec with `qwen2.5:1.5b`: 21 of 25 sentences sorted correctly, 0.25 s each, every day and time copied correctly. Three of the four misses made a ticket out of nothing, which is why step 2 waits for a yes. We wrote the sentences ourselves, so expect less on real speech.

### Screens

- **Chats, right pane.** The old desk's right pane comes back (380 px, a stack of cards), holding only what this version already has: how they sound (five scores, energy, mood) and the action, tone and speed. The **Ticket** card is then added on top. Not brought back: affect charts, turn list, update time, network picture, borrower card.
- **Tickets (`/tickets`).** The old promises page, for tickets. A **table** (number, borrower, type, close by, status) and a **board** with the columns Needs a person, Overdue, Due today, Upcoming and Closed. Choosing a ticket shows its details and history on the right, with a **Close** button.
- A few made-up tickets, marked "sample", fill the page. Two of them belong to the sample chats.

### Data

`ticket` (number, borrower, type, amount, close by, status `open`, `needs person` or `closed`, the borrower's words, how they sounded, sample or not) and `ticket_event` (what happened and on which call), in the same Postgres. The tables are created with the database, so this needs one flush (`docker compose down -v`). With the database stopped, the call still runs and the pane says the ticket was not saved. A ticket that needs a person stays so until it is closed, even if a later call is calm. Sample tickets get fresh dates each time the backend starts.

### Done when

1. Every way a call can end leaves exactly one new or updated ticket.
2. "I'll pay on Friday", then "yes", ends the call with a pay-by ticket for the right date, and no handoff.
3. A second call about the same thing updates the ticket and adds to its history.
4. After a lock no ticket can be agreed, and every decision is the same with recognition on or off.
5. The table and board show the same tickets with their closing dates, in the right columns.

**Checked 13 Dec** in the real pages on a fresh database, with a computer voice: seven calls, one for each ending.

| # | Result |
|---|---|
| 1 | Met: a yes, a yes to another day, **End call**, no answer to two check-ins, the button, a closed tab and a distressed voice each left one ticket. The distressed reading was a stand-in, as no computer voice triggers it |
| 2 | Met: pay by Friday 18 December, no handoff |
| 3 | Met: the same ticket moved to Saturday, with both calls in its history |
| 4 | Met, by tests. A lock during the read-back was also tried by hand: handed off, nothing agreed |
| 5 | Met: compared on the demo database, seven tickets matched, with at least one in every column |

Misses: amounts are not heard, so a promise is always for the full 5,000. No person has agreed a ticket by voice yet.

Not included: really calling back, reminders, editing tickets by hand, filters, and tickets on Talk or Dev.

## Call flow as a graph (approved and built 13 Dec)

Sohan's branch `origin/langgraph-flow` ends a call with a LangGraph graph (`lucent/closing.py`): each box lists the only boxes it may go to, our rules choose every edge, and the latch stays outside. This brings that idea into the ticket flow above. Everything not listed here stays as in this spec.

### Objective

Ava's turn on a live call runs through one graph, so judges can be shown every step she can take and that there is no other. It also adds two rules from the branch: a latest payment date the lender allows, offered once, and an ending for a call that goes in circles.

### Port by hand, do not merge

The two branches split before the demo cut. A git merge would bring back the files this version removed (`dialog.py`, the fixed voice lines, the old console and more).

| On the branch | Here |
|---|---|
| The graph in `closing.py` | **Take the shape**, as `lucent/flow.py`. It replaces `Closing.hear` in `tickets.py`; types, dates and fixed lines stay in `tickets.py` |
| Its ends: agreed date, latest date, person | **Become tickets**: pay by date, extension, call from a person |
| Latest date from `customers.json` | **Take the rule**, as one setting next to `OVERDUE` in `llm.py` (there is one made-up borrower) |
| Hand-off when the latest date is refused, or after 4 replies with no new step | **Change:** a ticket for a person, never a live hand-off. Here words do not reach the hand-off |
| `test_latch_proof.py` | **Take as it is**, minus its note about `guard.ts`. Tried 13 Dec on this branch's latch: passes (466 states, 469,728 steps) |
| Sarvam, Groq, `agent.py` | Leave: Ollama stays, and nothing leaves the laptop |
| `jsonstub.py` | Leave: only for a Windows laptop that blocks a DLL |
| Hindi lines, gentle line for a vulnerable borrower, "possibly evading", "words say yes, voice does not", hand-off card | Later |

### The graph

One run for each thing the borrower says. A locked call never enters it, and the lock is checked again before anything is spoken, as today.

```
listen ─┬─> agreed      yes to the read-back: save the ticket, goodbye
        ├─> read_again  yes, but to something else
        ├─> not_noted   no
        └─> sort ─┬─> talk       nothing to note: the reply model answers
                  ├─> ask_day    will pay, no day
                  ├─> last_date  wants longer than the lender allows
                  ├─> read_back  a ticket, waiting for a yes
                  └─> offer_person  the call is going in circles
```

`tickets.sort()` still names the type, so the model's answer is an input to the edge after `sort`. Code chooses the edge.

| Borrower | Ava |
|---|---|
| A pay date within the latest date | reads it back |
| More time, up to a day within it ("one more week") | reads it back as a pay date, unless the action says slow down |
| A later pay date, or asks for more time, first time | "The latest date I can offer is … . You would pay 5,000 rupees by then. Shall I note that?" A yes saves a pay-by ticket |
| The same while the action is "slow down" or "offer restructuring" | no date offered (a deadline is pressure): reads back an extension request |
| "No" to the latest date, or a later date again | reads back an extension request, for a person to decide |
| 4 replies in a row that reach no new step | reads back "call from a person" once |
| Anything else (call back, dispute, wrong person, and so on) | as today |

A "new step" is asking the day, offering the latest date or reading a ticket back, each counted the first time. The offer of a person only takes the place of the reply model, or of asking the day again: a ticket being read back or a "no" is never replaced.

### Commands, structure, style

```
cd backend && pip install -r requirements.txt     # new: langgraph==1.3.3
cd backend && python -m pytest tests
```

```
backend/lucent/flow.py             the graph: boxes, edges, the rule for each edge
backend/tests/test_flow.py         new
backend/tests/test_latch_proof.py  from the branch
```

Style as on the branch: each edge is a small function of the turn's facts, with no web or database code.

```python
def from_more_time(t):
    return "read_back" if t["offered"] or not t["may_offer_date"] else "last_date"
```

**The new dependency.** `langgraph` brings `langchain-core`, `langsmith`, `langgraph-sdk` and `meteorjson`. `meteorjson` is Trail of Bits' fork of `orjson`, on PyPI since 9 Dec; `langsmith` moved to it because of unfixed flaws in `orjson`. It is new, and its makers promise security fixes only until 31 May 2027. `LANGSMITH_TRACING` stays unset: tracing would send the borrower's words off the laptop.

### Done when

1. The compiled graph has exactly the edges drawn above (a test lists them).
2. Every row of the table has a test, and the ticket tests that exist today still pass. One changes: its pay date of 31 December is now past the latest date.
3. After a lock the graph does not run.
4. No path through the graph hands off, and the latch gives the same decisions with recognition on or off.
5. No latest date is offered while the action is "slow down and empathise" or "offer restructuring".
6. One live call: "I can pay next month" hears the latest date, "yes" leaves a pay-by ticket for that date.

**Checked 13 Dec:** 1 to 5 met by tests. 6 met **with a computer voice through the API**, not in the browser and not by a person: one calm voice got the date and the ticket; one read as angry was offered no date; one was misheard ([HOW_IT_WORKS.md](HOW_IT_WORKS.md), section 14). The first run failed because of how "I can pay next month" was sorted; fixed the same day. Then four calls in the browser, also with a computer voice: yes to the latest date (pay-by ticket), no to it (extension), "ten more days" (pay-by ticket, as it falls on the latest date) and a call going in circles (call from a person).

### Boundaries

- **Always:** fixed lines for anything about a ticket or a date; the date limit comes from code.
- **Ask first:** changing `latch.py`, `policy.py` or a threshold.
- **Never:** let the graph or a language model cause or stop a hand-off; push the branch or merge it whole.

### Decided

Approved 13 Dec with the defaults: the first choice in each.

1. **The latest date** is 10 days from the day of the call.
2. **Going in circles** gives a "call from a person" ticket, not a live hand-off.
3. **This branch keeps its safety rules.** The 12 Dec rules of `origin/langgraph-flow` (stressed, resigned and silence change nothing) would be a separate change.

## The five scores

The GRU gives only three probabilities: calm, angry, distressed. Stressed and resigned are rules that compare the voice with the borrower's own first 15 speaking seconds.

To show five scores, each rule also returns a strength from 0 to 1, where 0.5 is the point at which it fires. The screen marks these two as "rule", since they are not probabilities and the five do not add up to 1. Neither can fire in the first 15 speaking seconds.

## Database

Postgres 17 in Docker only. Three tables, named as in the artifact so the rest can be added later. `backend/db/schema.sql`:

```sql
create table call (
  call_id       text primary key,
  borrower_name text not null,
  overdue       numeric not null,
  started_at    timestamptz not null default now(),
  ended_at      timestamptz,
  status        text not null default 'ai' check (status in ('ai', 'human', 'ended')),
  model_version text not null,
  latched_at_s  real,
  latch_reason  text
);

create table call_second (          -- one row per second of the live call
  call_id text not null references call on delete cascade,
  t       real not null,
  speech  boolean not null,
  calm real, stressed real, angry real, distressed real, resigned real,
  arousal real, valence real,
  state text, red_flag text, action text, tone text,
  latched boolean not null,
  reason  text,
  primary key (call_id, t)
);

create table transcript_line (
  line_id bigint generated always as identity primary key,
  call_id text not null references call on delete cascade,
  at_s    real not null,
  speaker text not null check (speaker in ('ai', 'cust', 'sys')),
  text    text not null
);
```

- Only live calls from the Chats screen are stored. Audio never is.
- Left out: `borrower`, `human_agent`, `payment_promise` and the triggers. The lock is enforced in `latch.py`.
- **Flushing:** `docker compose down -v`, then `up`. The repo has never had a database, only a JSON file for promises, so there is nothing to migrate.

## Tech stack

| Part | Choice | Why |
|---|---|---|
| Emotion | emotion2vec+ large and our GRU `calls_e2v_s42`, m = 0.4 | As asked. `--engine e2v-base` stays as the fallback |
| Reply model | Ollama `qwen2.5:1.5b`, changed with `OLLAMA_MODEL` | About 1 GB, free (Apache 2.0). This Mac has 8 GB of memory |
| Hearing | Whisper `base`, already in the code; `small` if it mishears | Lighter |
| Speaking | The browser's built-in speech | Nothing to install, and it has a speed setting |
| Backend | Python 3.11, FastAPI, `psycopg` (new) | Plain SQL, no ORM |
| Frontend | Next.js 16, React 19, Tailwind | `zustand` and `vitest` removed |

The backend and Ollama run directly on the Mac. Only Postgres is in Docker.

## API

| Endpoint | Does |
|---|---|
| `GET /health` | Engine, and whether the GRU, tagger and Whisper are ready. The backend prints the state of Ollama and the database when it starts |
| `POST /talk` | Audio and history in; words heard and reply out (Talk screen) |
| `POST /calls?save=` | Start a call; `save` is on for Chats and off for Dev |
| `POST /calls/{id}/audio` | Audio in, one record per second out |
| `POST /calls/{id}/reply` | The agent's next line and its speed |
| `POST /calls/{id}/asked`, `/handoff`, `/stop` | Question asked; button pressed; call ended |
| `GET /calls/latest` | The last saved live call, so the third chat survives a reload |
| `GET /matrix`, `POST /matrix/run` | The rows; run a list of states through the real code |

## Project structure

```
backend/
  api/         app.py (routes), sessions.py (open calls)
  lucent/      pipeline, brief_states, flags, policy, latch, tagger, cry_addon, asr   (kept)
               model.py   GRU, emotion2vec+ and phone-line code, moved out of scripts/
               matrix.py  tone rows        llm.py  Ollama        store.py  SQL
  db/schema.sql
  tests/
frontend/src/
  app/         page.tsx (Chats), talk/, matrix/, dev/, api/lucent/
  components/  Chats/, Talk/, Matrix/, Dev/, ui/ (only the parts used)
compose.yaml   Postgres only
docs/          stale files removed; README and ARCHITECTURE rewritten at the end
```

**Removed on this branch:** home dashboard, console, promises, borrower account, scripted calls and `guard.ts`, collector tone, ethics and matched-pair panels, the server-side live line, fixed voice lines and `dialog.py`, the WavLM and clip engines, `backend/scripts/`, `backend/results/`, and the backend Docker image.

## Commands

```
docker compose up -d                                   # database, port 5434
ollama serve                                           # if it is not already running
ollama pull qwen2.5:1.5b                               # once
cd backend && python -m api                            # GRU engine by default
cd backend && python -m api --engine e2v-base          # without the GRU weights
cd backend && python -m pytest tests
cd frontend && npm run dev | npm run typecheck | npm run build
```

## Code style

Short functions, plain data, no layers for later. Rules hold no web or database code.

```python
def hand_off(self):
    """Someone asked for a person. The reading is a silent one, so it counts as neither calm nor distress."""
    self.tone = None
    return self.guard.step(SKIPPED["no answer"], Action.HAND_OFF)
```

## Testing

Pytest only, with a stand-in for the emotion model. No end-to-end suite.

- Existing latch, flags and pipeline tests stay.
- New: every matrix row gives its tone; after a lock the reply model is never called; the records are identical with speech recognition on and off.
- By hand: each screen once in the browser, and one full live call.

## Success criteria

1. `main` is untouched and the app has exactly four screens.
2. On Talk, a spoken sentence gets a spoken reply.
3. A live call shows a new reading every speaking second without falling behind.
4. Tense speech changes the agent's wording and speed on its next reply.
5. Distress locks the call: the agent stops, says the handoff line and never replies again.
6. Feeding the Matrix screen "distressed, distressed" returns a locked handoff, and nothing after it unlocks.
7. After a live call, all three tables hold its rows, in the Docker database.
8. Tests, typecheck and build pass.

## Boundaries

- **Always:** every action goes through `CallGuard`; mock chats are labelled as samples.
- **Ask first:** changing a threshold, adding a dependency not listed here, anything on `main`.
- **Never:** use words in the decision; commit data or weights; play restricted dataset audio ([DEMO.md](DEMO.md)); touch `CRY_CUT` or the tagger rule.

No login, rate limits or hardening: it runs on one laptop.

## Results

Checked 13 Dec on the demo Mac, in the real pages, from a fresh clone set up with the README. **The "borrower" was a computer voice.** Later that day one team member acted upset and was handed off after 5 seconds of speech (distressed 0.68 and 0.66), as intended.

| # | Criterion | Result |
|---|---|---|
| 1 | `main` untouched, four screens | Met |
| 2 | Talk: a spoken sentence gets a spoken reply | Met |
| 3 | A reading every speaking second, without falling behind | Met: 28 s of non-stop speech, median 166 ms, slowest 199 ms, nothing queued |
| 4 | Tense speech changes the wording and speed of the next reply | **Partly:** the speed always changes. The wording often does, but the reply model is small and not reliable |
| 5 | Distress locks the call for good | Met **with a stand-in**: the emotion model was made to say "distressed", as no computer voice triggers it. Ava stopped and did not speak again |
| 6 | Matrix: "distressed, distressed" locks, nothing unlocks | Met |
| 7 | All three tables hold the call | Met |
| 8 | Tests, typecheck and build pass | Met |

Open: calm and upset calls by real people. Neutral computer voices often read as angry ([HOW_IT_WORKS.md](HOW_IT_WORKS.md), section 14).

## Out of scope (for later)

Hindi replies, promises to pay, borrower records, a real person joining, interrupting the agent, the vulnerable-borrower switch on live calls (it stays on Dev), audio file input, scripted calls, matched pair, evaluation scripts. The finals require the matched pair and the results table, so those still come from `main`.

## Assumptions

Not confirmed one by one; say so if any is wrong.

1. English only. A model this small is weak in Hindi.
2. The GRU weights can be downloaded (done 13 Dec).
3. The **Talk to a person** button replaces the spoken "I want a person" trigger.

## V2: parts brought back from `main`

Status: **approved 13 Dec with its three defaults, P1, P2 and E1 to E6 built (tasks 28 to 33).** Tasks 28 to 35 in [tasks/todo.md](../tasks/todo.md). Everything above still holds unless this section changes it.

### Objective

During a live call, a judge can see how the voice moved over time, what the latch still allows, and, on a handoff, an alert that cannot be missed. All of it is shown from values the backend already sends. No decision changes.

### Port by hand, do not merge

`main`'s screens read a desk store, scripted calls and `guard.ts`, which this branch removed. Copy the look and the small parts (`LineChart`, the modal, the action grid) and feed them from `useDevSession`'s records. No store library.

### P1. Voice over time (the emotion graph)

A card in the Chats right pane, below "Action and tone".

- Line charts of energy and mood (−1 to 1), then calm, angry and distressed (0 to 100%). The last three are the scores **as the latch weighs them**, so they match the bars above (`main` plots them before the distress scaling).
- Stressed and resigned stay as bars only: they are rule strengths, not probabilities.
- Silence leaves a gap. Shading starts at the second the call locked, or at the last reading if the button or a failure locked it. Hovering reads one second.
- The time axis is **seconds listened**, not the chat's clock: nothing is analysed while Ava speaks. The card says so.
- The last 300 s are kept, as now.
- Sample chats and a call reloaded from the database show a line of text, not a graph. No made-up curves.

### P2. Handoff alert and popup

Shown for every handoff: latch, **Talk to a person**, lost connection, reply model failure.

- **Popup**, over the Chats screen: "A person is needed now", the borrower's name and overdue amount, the reason, the time on the chat's clock, the last state heard, and the ticket number once it is saved.
- Buttons as on `main`: **Take the call** and **Send to Rosa Lindqvist**. There is no other way to close it. Each adds one line to the chat, marked simulated. Nothing else happens and nothing new is saved.
- **Alert**: a red banner stays at the top of the chat for the rest of the call: "Locked to a person at MM:SS", the reason, and who took it.
- Use the browser's `<dialog>` with `showModal()`, so focus stays inside; block Escape.
- The popup must show even while a sample chat is open (the live call is only hidden then).
- A locked call reloaded from the database shows the banner, not the popup.
- Ava's handoff line is spoken as today; the popup does not wait for it or delay it.

`POST /calls` also returns `borrower` and `overdue`. This is the only backend change.

### P3. Easy wins

| # | Feature | What it shows | Why bring it | Size |
|---|---|---|---|---|
| E1 | **Allowed actions** | All six actions in "Action and tone": the one in force is dark, blocked ones are struck through, "pressure" is tagged, and one line says why | The brief's rule that nothing escalates after distress, visible at a glance | Small |
| E2 | **Update time** | Last, median and 95th percentile ms, against the 500 ms target | A success metric of the brief. `lib/latency.ts` is already here | Very small |
| E3 | **Turns** | One row for each thing said: time span, state, confidence | The brief asks for a state per turn | Very small |
| E4 | **Red flags** | "Sudden calm after anger" and "No reply to a question", with the second first raised | Both are promised in our abstract and are invisible today except as a tone | Very small |
| E5 | **Vulnerable borrower** switch | A tick box beside **Start talking live**; the backend already takes `vulnerable=1`. The pane says "no pressure" | The brief names vulnerability as well as distress | Very small |
| E6 | **Ethics and fairness** note | A button in the top bar opening a short note, rewritten for this branch: words are transcribed for replies and tickets but never decide; transcript and readings are saved locally, audio never | The brief requires the note; today it can only be shown from `main` | Small |
| E7 | **Play a recorded take** on Dev | Choose an audio file; the browser turns it into 16 kHz and sends it through the same call route. Team recordings only, with consent | The brief requires a matched pair through the real model, which this branch cannot show | Medium |

Build order: P2, E1, P1, E2 to E5, E6, E7. Each step leaves a working demo, so we can stop after any.

### Not brought back

| Feature | Why not |
|---|---|
| Voice-to-state network picture | An illustration, not the model; easy to mistake for its weights |
| Borrower card | One made-up borrower; the popup shows the two facts that matter |
| Scripted calls, "Same words, two outcomes" | Need `guard.ts` and the scripts, and are not model readings. E7 covers the brief |
| Collector tone flag | Scripted; no model detects it |
| Home, console, suggested lines, whisper bar, wrap-up, borrower account | They need a desk with several calls and a person who joins |

### Commands, structure, style

Unchanged from above. No new packages.

```
frontend/src/components/Chats/    VoiceChart, ActionGrid, HandoffPopup, CallStats (turns, update time, flags)
frontend/src/components/ui/       LineChart (from main)
frontend/src/components/layout/   EthicsNote
```

A card takes records and draws them; it holds no rules of its own:

```tsx
const points = records.map((r) => ({ t: r.t, value: r.speech ? (r.scores?.distressed ?? null) : null }));
```

### Testing

`npm run typecheck`, `npm run build`, `python -m pytest tests` (one test for the two new fields), then each item by hand in the browser. There is no frontend test runner on this branch, and we do not add one.

### Done when

1. A live call draws all five charts, with a gap for silence and shading from the lock.
2. Each of the four ways to hand off opens the popup, which closes only by one of its two buttons, and leaves the banner.
3. After a lock the action grid shows only "hand off to a human" as allowed.
4. With the vulnerable box ticked, no calm speech ever opens a pressure action.
5. The turn list and update times match what Dev shows for the same kind of call.
6. Two recorded takes of the same words can be played one after the other on Dev (E7).
7. Records, tones and tickets are the same as before this change; all existing tests pass.

### Boundaries

- **Always:** screens only show what the backend decided.
- **Ask first:** changing `latch.py`, `policy.py`, `matrix.py` or a threshold; adding a package.
- **Never:** let words reach the graph or the decision; draw invented readings; play restricted dataset audio ([DEMO.md](DEMO.md)).

### Decided

Approved 13 Dec with the defaults.

1. **Alert and popup** = the popup plus a banner that stays. No sound.
2. **Popup buttons:** `main`'s two.
3. **Before 15 Dec:** P1, P2 and E1 to E6. E7 only if real voices have been tried by then.

### Results

Checked 13 Dec in the real page, with saving switched off and a **synthetic tone** as the microphone. No person has tried it yet.

| # | Done when | Result |
|---|---|---|
| 1 | Five charts, gaps, shading from the lock | Met |
| 2 | Every way to hand off opens the popup | **Partly:** the button, a lock (unusable audio) and a lost connection did. A failed reply was not tried. Escape did not close it |
| 3 | After a lock only a handoff is allowed | Met |
| 4 | Vulnerable: calm speech opens no pressure | Met |
| 5 | Turns and update times match Dev | **Not compared.** Seen on Chats only: median 185 ms |
| 6 | Two takes played on Dev | Not built (E7) |
| 7 | Decisions, tones and tickets unchanged | Met: the only backend change adds two fields; 231 tests pass |

Also not tried: the banner on a locked call reloaded from the database, a call past 300 s, and the popup's borrower name from a restarted backend (the test page added it).

## V3: the borrower's profile joins the matrix

Status: **approved 13 Dec with its three defaults. Built: tasks 36 to 42 (13 Dec), results below. No real voice tried yet.** Tasks 36 to 42 in [tasks/todo.md](../tasks/todo.md). Everything above still holds unless this section changes it.

### Objective

Three made-up borrowers can be called, each with their details seeded in the database. The same voice gets a different tone, pace, dialogue and handoff point depending on who it is. Judges should see both the difference and the reason for it.

The matrix gets one new input:

```
voice, every second ──┐
                      ├─> matrix ─> ladder ─> latch ─> action, tone, speed, handoff
profile, from the db ─┘
transcript ─────────────> reply and tickets only, never the matrix (unchanged)
```

The emotion readings come from the voice alone, as now. The profile never changes a score.

### The one safety rule

**A profile may make Ava gentler or hand off sooner. It never makes pressure or a handoff harder to reach than the latch allows.** "More pushy" changes how Ava asks once the latch has already opened pressure (3 calm, confident seconds), not when it opens. `latch.py`, `policy.py` and every existing threshold stay as they are.

### Traits, and what each changes

Each trait is worked out from stored facts, so it can be explained.

| Trait | From | Changes |
|---|---|---|
| **Senior** | age 60 or more | Every tone and the greeting are spoken at 0.85 of the speed, never under 0.75. Simple words, one thing at a time, asked for in the borrower's own instructions: asked for in the tone, the model made details up (10 of 40 replies against 4) |
| **Unlikely to pay** | 2 or more broken promises | Once pressure is open: firm and direct, asks for a date and the full amount, and asks again if they avoid it. Before that: to the point. Latest date 5 days, not 10 |
| **HNI** | segment `hni` | Hands off after **5 speaking seconds in a row** that are stressed, angry, resigned, distressed or unsure. The usual 2 of 3 distressed rule also applies. Respectful and unhurried |
| **Vulnerable** | recorded on the borrower | Never pressure (the latch does this today). Instalments are offered first. No latest date is offered, as a deadline is pressure |

Vulnerable wins over every other trait.

The HNI handoff is the matrix asking the latch for "hand off to a human", which it always allows. The screen gives the reason: "needs help: tense for 5 seconds (priority customer)".

### The three borrowers

All fictional. The names come from `main`.

| | Priya Sharma | Rahul Verma | Suresh Patil |
|---|---|---|---|
| Story | First late payment | Broke two promises | Harvest failed |
| Age | 34 | 29 | 63 |
| Loan | Home loan | Personal loan | Tractor loan |
| Overdue | ₹42,000 | ₹16,800 | ₹34,500 |
| Days late | 12 | 41 | 92 |
| Broken promises | 0 | 2 | 0 |
| Traits | HNI | Unlikely to pay | Senior, vulnerable |
| Latest date | 10 days | 5 days | none |
| Ava's manner | Short, courteous reminder | Direct, wants a date | Slow, patient, instalments first |

Each has their own greeting (with their name and "This call is assisted by AI"), loan facts in the reply model's instructions, their own amount in every read-back and ticket, and two or three earlier contacts. Their history is not given to the reply model, so she cannot repeat it (telling her not to made it invent some).

### Screens

- **Chats:** the three borrowers replace "Live call" in the left list; the two samples stay. While a call is on, the other two cannot start one.
- **Right pane:** a **Profile** card with their details, history and "What this changes", one line for each trait.
- **Matrix:** a choice of "no profile" or one of the three beside **Try it**, and a small table of the traits. The same clicks give different results.
- The **Vulnerable borrower** box built in V2 goes: the profile carries it.
- Talk and Dev take no profile.

### Data

```sql
create table if not exists borrower (
  borrower_id      text primary key,
  name             text not null unique,   -- calls and tickets already point at the name
  age              int  not null,
  city             text not null,
  loan_type        text not null,
  emi              numeric not null,
  overdue          numeric not null,
  days_late        int  not null,
  broken_promises  int  not null,
  segment          text not null check (segment in ('retail', 'hni')),
  vulnerable       boolean not null,
  greeting         text not null,
  notes            text not null,          -- for the reply model
  history          jsonb not null          -- [{date, summary}]
);
```

- The rows are written in one place in code and upserted each time the backend starts, so **no flush is needed** and saved calls and tickets stay.
- The call reads the row from the database. With the database stopped, it uses the same rows from code and the screen says nothing is saved, as today.

### API

| Endpoint | Change |
|---|---|
| `GET /borrowers` | New: the three, with their traits and "what this changes" |
| `POST /calls?borrower=` | Takes the profile; no `borrower` means no profile |
| `GET /calls/latest?borrower=` | That borrower's last call |
| `POST /matrix/run` `{inputs, borrower}` | Runs the same rules with a profile |

### Commands, structure, style

Unchanged, and no new packages.

```
backend/lucent/profiles.py   the three rows, the traits, what they change. No words, no database
backend/lucent/matrix.py     Matrix(profile)
backend/lucent/llm.py        the prompt and fixed lines take the borrower
backend/lucent/store.py      seeds and reads the borrowers
backend/db/borrower.sql      the new table, run by the backend at each start
frontend/src/components/Chats/ProfileCard.tsx
```

A trait is a plain rule:

```python
def senior(profile):
    return profile is not None and profile.age >= 60
```

### Testing

`python -m pytest tests`, typecheck, build. New tests: each trait's effect; a profile never opens pressure earlier or locks later than no profile, over random runs of states; `matrix.py` and `profiles.py` cannot import anything that sees words; every record is the same with recognition on and off, for each borrower.

### Done when

1. The database holds the three rows after the backend starts, and a restart does not duplicate them or delete calls and tickets.
2. The same "angry, angry, angry, angry, angry" on the Matrix screen hands off for Priya and not for the other two.
3. The same calm run: Rahul gets the firm tone, Priya the usual persistent one, Suresh never gets pressure.
4. Suresh is spoken to more slowly than the others in every tone.
5. One live call to each: their own greeting, amount in the read-back, and ticket under their name.
6. No profile behaves exactly as today.

### Boundaries

- **Always:** every action goes through the latch; borrowers are fictional.
- **Ask first:** changing `latch.py`, `policy.py`, an existing threshold, or the numbers in the trait table.
- **Never:** give the matrix the transcript or anything made from it; let a profile loosen the latch.

### Out of scope

Editing profiles in the app; choosing the language; learning "unlikely to pay" from data; profiles from a real customer system.

### Risks

- A neutral voice often reads as angry (still open), so Priya may be handed off for speaking normally. Try it with a real voice; raise the 5 seconds if so.
- Treating people by wealth and age is a fairness question a judge may ask: wealthier borrowers reach a person sooner. The answer we can give is that no profile gets less protection than the default.
- The reply model is small. Speed, handoff and latest date are certain; wording follows the profile only mostly.

### Decided

Approved 13 Dec with the defaults.

1. **HNI handoff** after 5 tense speaking seconds in a row.
2. **Unlikely to pay** as in the table. Ava never warns about consequences.
3. **The Vulnerable box goes;** the profile carries it.

### Results (13 Dec)

263 backend tests, typecheck and build pass. Screens tried with a stand-in voice model and synthetic tones, saving off.

| Done when | Result |
|---|---|
| 1. Three rows, no duplicates, calls and tickets kept | Met (test and the demo database) |
| 2. Five "angry" on the Matrix screen hands off Priya only | Met |
| 3. Same calm run: Rahul firm, Priya persistent, Suresh no pressure | Met |
| 4. Suresh spoken to more slowly in every tone | Met (0.85; his slow tones 0.75) |
| 5. One live call to each: greeting, amount in the read-back, ticket under their name | **Partly:** greetings seen in the browser; amount and ticket tested in the API only. No real voice, no saved call from the screen |
| 6. No profile behaves as before | Met (tests) |

Also not tried: whether a real neutral voice sounds angry to the model for 5 s and hands Priya off. The reply model still sometimes invents a date, and can ask Suresh for one in its own words.


## V4: a temporary profile on the Matrix screen

Status: **approved and built 13 Dec**, as a form: it shows the chosen borrower's four facts, and editing any of them makes the profile Custom. Seen in the browser with a stand-in voice model; nothing is written to the database.

### Objective

A judge, or one of us, can make up a borrower on the Matrix screen and see what the matrix would do for them: "what about a 70 year old priority customer?". The three seeded borrowers and "No profile" stay as they are (V3).

### New behaviour

A form, **Who is being called**, holds No profile, the three names and **Custom**, and the only four facts the matrix reads:

| Control | Values | With No profile |
|---|---|---|
| Age | 18 to 100 | 35 |
| Broken promises | 0 to 10 | 0 |
| Segment | Retail, HNI | Retail |
| Vulnerable | tick box | off |

- Changing any of them runs the same seconds again, as switching borrower does today.
- Under the controls: the traits these facts give, and "What this changes", one line each. With none: "Same as no profile."
- The traits and the lines come from the backend. No rule is worked out in the browser.
- The profile is never saved. It is gone on reload, and cannot be called.

### API

`POST /matrix/run` also takes `profile: {age, broken_promises, segment, vulnerable}`, in place of `borrower`, and returns `traits` and `changes` beside `seconds`. Both at once, or a value out of range, is an error (422).

### Structure and style

No new files or packages. `traits()` and `changes()` in `lucent/profiles.py` already read only those four facts; `api/app.py` gets the input shape, `Matrix/MatrixPage.tsx` the controls.

### Testing

`python -m pytest tests`, typecheck, build. New tests: a custom profile with Priya's, Rahul's or Suresh's facts runs exactly as they do; one with no trait runs as no profile; bad input is refused.

### Done when

1. Age 65, HNI: five "angry" clicks hand off, and the speed is below the usual one.
2. Two broken promises: five "calm" clicks give the firm tone. Ticking Vulnerable takes the pressure away at once.
3. Nothing is written to the database.

### Boundaries

As V3. The thresholds (60 years, 2 promises, 5 seconds) are not editable here.

### Out of scope

Saving or naming a custom profile; calling it live; editing the three borrowers; changing thresholds.
