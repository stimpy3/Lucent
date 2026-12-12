# Spec: Lucent minimal demo (V1, branch `demo/soumil`)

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

The numbers are the ones already in `latch.py`, `policy.py`, `brief_states.py` and `flags.py`, and they match the PDF. Only the tone columns are new.

**Tone changes**

| Voice | Action | Tone given to the agent | Speed |
|---|---|---|---|
| Calm | continue | warm, normal | 1.0 |
| Calm at 0.70 or more for 3 s in a row, no flag, not cooling down | push for payment today | more persistent: politely ask for a date and amount | 1.1 |
| Stressed | slow down and empathise | slower, reassuring, one question at a time | 0.85 |
| Angry | slow down and empathise | slower, apologetic, let them finish | 0.85 |
| Resigned | slow down and empathise | slowest, gentle, no request for money | 0.8 |
| One distressed or unsure second (a second one hands off) | slow down and empathise | slower, reassuring, no request for money | 0.85 |
| Any of those three for 20 speaking seconds | offer restructuring | apologetic, offer a later date or smaller instalments | 0.85 |
| Calm again, under 10 s | stay on the tense row | same as before | same |
| Calm again, next 60 calm s | continue | warm, no persistence | 1.0 |
| Silent 8 s after Ava speaks, or sudden quiet after anger | no pressure, shown on screen | gentle check-in | 0.85 |

**Handoff** (locks for the rest of the call)

| Trigger | Rule |
|---|---|
| Distressed or unsure | 2 of the last 3 speaking seconds. Unsure = confidence under 0.5 |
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
docker compose up -d                                   # database, port 5433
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
