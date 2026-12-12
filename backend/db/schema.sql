-- Runs once, when the database is created. After changing it: docker compose down -v, then up -d.
-- Only live calls from the Chats screen are saved. Audio never is.

create table call (
  call_id       text primary key,
  borrower_name text not null,
  overdue       numeric not null,
  started_at    timestamptz not null default now(),
  ended_at      timestamptz,
  status        text not null default 'ai' check (status in ('ai', 'human', 'ended')),
  model_version text not null,
  latched_at_s  real,                 -- seconds since started_at
  latch_reason  text
);

create table call_second (            -- one row per second the agent listened
  call_id text not null references call on delete cascade,
  t       real not null,              -- seconds listened so far: the clock stops while the agent speaks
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
  at_s    real not null,              -- seconds since started_at
  speaker text not null check (speaker in ('ai', 'cust', 'sys')),
  text    text not null
);
