-- Run by the backend at each start (store.seed_borrowers), so an existing database needs no flush.
-- The rows come from lucent/profiles.py.
create table if not exists borrower (
  borrower_id     text primary key,
  name            text not null unique,     -- calls and tickets already point at the name
  age             int not null,
  city            text not null,
  loan_type       text not null,
  emi             int not null,
  overdue         int not null,
  days_late       int not null,
  broken_promises int not null,
  segment         text not null check (segment in ('retail', 'hni')),
  vulnerable      boolean not null,
  greeting        text not null,
  notes           text not null,            -- for the reply model
  history         jsonb not null            -- [{date, summary}]
);
