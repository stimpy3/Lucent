"""Ticket types, closing dates, and what is done with the model's answer. How well the model sorts is
measured separately: python -m tests.ticket_sentences"""
from datetime import datetime
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from lucent import llm
from lucent.store import URL, Store
from lucent.tickets import NONE, SPOKEN, TYPES, close_by, needs_person, samples, sort, when

MONDAY = datetime(2026, 12, 14, 10, 0)


@pytest.mark.parametrize("words, expected", [
    ("in 30 minutes", "2026-12-14 10:30"),
    ("after half an hour", "2026-12-14 10:30"),
    ("in an hour", "2026-12-14 11:00"),
    ("a couple of hours", "2026-12-14 12:00"),
    ("Friday", "2026-12-18 11:00"),
    ("on Monday", "2026-12-21 11:00"),
    ("Friday at five", "2026-12-18 17:00"),
    ("Thursday morning", "2026-12-17 10:00"),
    ("tomorrow at eleven", "2026-12-15 11:00"),
    ("the day after tomorrow", "2026-12-16 11:00"),
    ("today", "2026-12-14 11:00"),
    ("tonight", "2026-12-14 18:00"),
    ("at eight in the evening", "2026-12-14 20:00"),
    ("after 6 p.m.", "2026-12-14 18:00"),
    ("5:30", "2026-12-14 17:30"),
    ("at 9 am", "2026-12-15 09:00"),            # already past today
    ("by 5 pm", "2026-12-14 17:00"),
    ("on the twentieth", "2026-12-20 11:00"),
    ("the twenty-fifth", "2026-12-25 11:00"),
    ("by the 5th", "2027-01-05 11:00"),
    ("20 December", "2026-12-20 11:00"),
    ("January 3rd", "2027-01-03 11:00"),
    ("the tenth of next month", "2027-01-10 11:00"),
    ("ten more days", "2026-12-24 11:00"),
    ("one more week", "2026-12-21 11:00"),
    ("next week", "2026-12-21 11:00"),
    ("next month", "2027-01-14 11:00"),
    ("the end of the month", "2026-12-31 11:00"),
])
def test_the_words_we_know_give_a_day_and_time(words, expected):
    assert f"{when(words, MONDAY):%Y-%m-%d %H:%M}" == expected


@pytest.mark.parametrize("words", ["", "soon", "when I can", "some more time", "last week", "two days ago",
                                   "the first time", "the 45th", "at 99"])
def test_anything_else_gives_no_day(words):
    assert when(words, MONDAY) is None


def test_a_month_that_is_too_short_gives_its_last_day():
    assert when("in one month", datetime(2027, 1, 31, 10)).date().isoformat() == "2027-02-28"


@pytest.mark.parametrize("kind, words, expected", [
    ("promise", "Friday at five", "2026-12-18 23:59"),      # to the end of that day
    ("call_back", "in 30 minutes", "2026-12-14 10:30"),
    ("call_back", "later", "2026-12-15 11:00"),
    ("person", "", "2026-12-15 19:00"),
    ("extension", "ten more days", "2026-12-16 19:00"),     # when we answer, not when they pay
    ("smaller_instalments", "", "2026-12-16 19:00"),
    ("already_paid", "last week", "2026-12-16 19:00"),
    ("dispute", "", "2026-12-21 19:00"),
    ("wrong_person", "", "2026-12-16 19:00"),
    ("refused", "", "2026-12-21 19:00"),
    ("handed_off", "", "2026-12-14 19:00"),
    ("no_outcome", "", "2026-12-15 11:00"),
])
def test_every_type_has_a_closing_date(kind, words, expected):
    assert f"{close_by(kind, words, MONDAY):%Y-%m-%d %H:%M}" == expected


def test_the_closing_dates_cover_every_type_and_only_a_promise_needs_the_borrowers_day():
    assert [kind for kind in TYPES if close_by(kind, "", MONDAY) is None] == ["promise"]


def test_a_handoff_late_in_the_evening_is_for_the_next_day():
    assert close_by("handed_off", "", datetime(2026, 12, 14, 21)) == datetime(2026, 12, 15, 19)


@pytest.mark.parametrize("answer, expected", [
    ('{"type": "promise", "when": "on Friday."}', ("promise", "on Friday")),
    ('{"type": "promise", "when": "on Tuesday"}', ("promise", "")),     # a day they did not say
    ('{"type": "promi', (NONE, "")),
])
def test_what_the_model_answers_is_checked(monkeypatch, answer, expected):
    monkeypatch.setattr(llm, "ask", lambda *args, **kwargs: answer)
    assert sort("I'll pay on Friday.") == expected


def test_the_model_cannot_choose_the_types_that_only_code_sets():
    assert not {"handed_off", "no_outcome"} & set(SPOKEN)


@pytest.mark.parametrize("kind, state, flag, expected", [
    ("promise", "calm", None, False), ("promise", "angry", None, False),
    ("promise", "resigned", None, True), ("promise", "distressed", None, True),
    ("promise", "calm", "sudden_calm", True), ("extension", "calm", None, True)])
def test_a_promise_is_only_firm_from_someone_who_sounded_well(kind, state, flag, expected):
    assert needs_person(kind, state, flag) is expected


# ---- saving, in a schema of its own in the demo's Postgres. Skipped if it is not running. ----

@pytest.fixture
def store():
    with_schema = f"{URL}?options=-csearch_path%3Dlucent_test"
    if not Store().ready():
        pytest.skip("needs docker compose up -d")
    with psycopg.connect(URL, autocommit=True) as db:
        db.execute("drop schema if exists lucent_test cascade")
        db.execute("create schema lucent_test")
        with psycopg.connect(with_schema) as inside:
            inside.execute((Path(__file__).parent.parent / "db/schema.sql").read_text())
        yield Store(with_schema)
        db.execute("drop schema lucent_test cascade")


def promise(store, call_id, words="on Friday", person=False, kind="promise", borrower="Demo borrower"):
    store.start(call_id, borrower, 5000, "stand-in")
    return store.ticket(call_id, borrower, 5000, kind, words, "calm", person, close_by(kind, words, MONDAY))


def test_a_second_call_about_the_same_thing_updates_the_ticket(store):
    first, second = promise(store, "a"), promise(store, "b", "on Saturday")
    assert (first["new"], second["new"]) == (True, False) and first["number"] == second["number"] == 101
    [saved] = store.tickets()
    assert saved["close_by"] == datetime(2026, 12, 19, 23, 59).astimezone() and saved["words"] == "on Saturday"
    assert [(e["what"], e["call_id"], e["words"]) for e in saved["events"]] == [
        ("made", "a", "on Friday"), ("updated", "b", "on Saturday")]


def test_another_type_or_borrower_gets_its_own_ticket(store):
    promise(store, "a"), promise(store, "b", kind="dispute"), promise(store, "c", borrower="Someone else")
    assert len(store.tickets()) == 3


def test_a_closed_ticket_stays_closed_and_the_next_call_makes_a_new_one(store):
    number = promise(store, "a")["number"]
    assert store.close_ticket(number) and store.close_ticket(number)        # twice is one event
    assert store.close_ticket(999) is False
    assert promise(store, "b")["number"] != number
    old = next(t for t in store.tickets() if t["number"] == number)
    assert old["status"] == "closed" and [e["what"] for e in old["events"]] == ["made", "closed"]


def test_a_ticket_that_needs_a_person_stays_so_after_a_calm_call(store):
    promise(store, "a", person=True)
    assert promise(store, "b")["status"] == "needs person"


def test_the_samples_come_back_fresh_and_leave_real_tickets_alone(store):
    store.sample_tickets()
    store.close_ticket(1)
    real = promise(store, "a", borrower="Rohan Mehta")      # the sample's name: still its own ticket
    store.sample_tickets()
    saved = {t["number"]: t for t in store.tickets()}
    assert real["new"] and set(saved) == {1, 2, 3, 4, 5, 6, 101}
    assert saved[1]["status"] == "open" and [t["number"] for t in saved.values() if not t["sample"]] == [101]


def test_the_samples_fill_every_column_of_the_board():
    now = datetime(2026, 12, 16, 15)
    rows = list(samples(now))
    assert {r["status"] for r in rows} == {"open", "needs person", "closed"}
    days = {(r["close_by"].date() - now.date()).days for r in rows if r["status"] == "open"}
    assert min(days) < 0 and 0 in days and max(days) > 0


def test_the_routes_name_the_type_and_say_when_the_database_is_stopped(store):
    promise(store, "a")
    client = TestClient(create_app(None, store=store))
    [ticket] = client.get("/tickets").json()
    assert (ticket["label"], ticket["next"], ticket["status"]) == ("Pay by date", "check the payment", "open")
    assert client.post("/tickets/101/close").status_code == 200
    assert client.post("/tickets/7/close").status_code == 404
    stopped = TestClient(create_app(None, store=Store("postgresql://lucent:lucent@127.0.0.1:1/lucent")))
    assert stopped.get("/tickets").json() is None and stopped.post("/tickets/101/close").status_code == 503
