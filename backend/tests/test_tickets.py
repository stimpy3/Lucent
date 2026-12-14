"""Ticket types, closing dates, and what is done with the model's answer. How well the model sorts is
measured separately: python -m tests.ticket_sentences"""
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from lucent.store import Store
from lucent import llm, tickets
from lucent.flow import Closing
from lucent.tickets import (NONE, NOT_NOTED, SPOKEN, TYPES, WHICH_DAY, close_by, goodbye, greeting,
                            needs_person, read_back, samples, sort, when)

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


@pytest.mark.parametrize("said, kind, expected", [
    ("Hello, who is this?", "wrong_person", NONE), ("How much do I owe?", "dispute", NONE),
    ("Can I get ten more days?", "extension", "extension"), ("This is the wrong number.", "wrong_person", "wrong_person")])
def test_a_question_is_only_a_ticket_if_it_asks_for_something(monkeypatch, said, kind, expected):
    monkeypatch.setattr(llm, "ask", lambda *args, **kwargs: f'{{"type": "{kind}", "when": ""}}')
    assert sort(said)[0] == expected


@pytest.mark.parametrize("said, kind", [
    ("I can pay next month.", "promise"), ("I can only pay on Friday", "promise"), ("I\u2019ll pay tomorrow", "promise"),
    ("I can pay half next month", "smaller_instalments"), ("I can pay 2000 on Friday", "smaller_instalments"),
    ("I will not pay on Friday", "smaller_instalments"), ("I can pay in parts from next month", "smaller_instalments"),
    ("I can pay", "smaller_instalments")])
def test_a_plain_i_can_pay_with_a_day_is_a_promise_whatever_the_model_says(monkeypatch, said, kind):
    monkeypatch.setattr(llm, "ask", lambda *a, **k: '{"type": "smaller_instalments", "when": ""}')
    assert sort(said)[0] == kind


def test_the_model_cannot_choose_the_types_that_only_code_sets():
    assert not {"handed_off", "no_outcome"} & set(SPOKEN)


@pytest.mark.parametrize("kind, state, flag, expected", [
    ("promise", "calm", None, False), ("promise", "angry", None, False),
    ("promise", "resigned", None, True), ("promise", "distressed", None, True),
    ("promise", "calm", "sudden_calm", True), ("extension", "calm", None, True)])
def test_a_promise_is_only_firm_from_someone_who_sounded_well(kind, state, flag, expected):
    assert needs_person(kind, state, flag) is expected


# ---- agreeing a ticket. The model's sorting is a stand-in: (what is said) -> (type, words for a day) ----

FRIDAY = "You will pay 5,000 rupees by Friday 18 December. Shall I note that?"


def talk(monkeypatch, sorted_as, *said, may_ask=True, asked=None):
    """Says each thing in turn -> Ava's lines, and what was agreed at the end."""
    monkeypatch.setattr(tickets, "sort", lambda text, asked="": sorted_as.get(text, (NONE, "")))
    closing, lines, line, agreed = Closing(), [], "Hello?", None
    for text in said:
        line, agreed = closing.hear(text, asked or line, may_ask, MONDAY, may_offer_date=may_ask)
        lines.append(line)
    return lines, agreed


PAY = {"I'll pay on Friday": ("promise", "on Friday"), "I will pay": ("promise", "")}


def test_a_promise_is_read_back_and_agreed_with_a_yes(monkeypatch):
    lines, agreed = talk(monkeypatch, PAY, "I'll pay on Friday", "Yes, please.")
    assert lines == [FRIDAY, None]
    assert (agreed.kind, agreed.said, agreed.close_by) == ("promise", "I'll pay on Friday", datetime(2026, 12, 18, 23, 59))


@pytest.mark.parametrize("answer, agrees", [
    ("Yes", True), ("Yeah, sure.", True), ("Okay, that's fine, thank you.", True), ("Yes, on Friday.", True),
    ("Sounds good, yes", True), ("No", False), ("Yes, but I lost my job", False), ("Okay, who is this?", False),
    ("Hmm", False), ("Not on Friday", False), ("Yes, Saturday", False), ("That is not correct", False)])
def test_only_a_plain_yes_agrees(monkeypatch, answer, agrees):
    _, agreed = talk(monkeypatch, PAY, "I'll pay on Friday", answer)
    assert bool(agreed) is agrees


def test_a_no_drops_it_and_a_later_yes_agrees_to_nothing(monkeypatch):
    lines, agreed = talk(monkeypatch, PAY, "I'll pay on Friday", "No.", "Yes")
    assert lines == [FRIDAY, NOT_NOTED, None] and agreed is None


def test_another_day_is_read_back_again(monkeypatch):
    lines, agreed = talk(monkeypatch, PAY, "I'll pay on Friday", "No, Saturday.", "Yes")
    assert "Saturday 19 December" in lines[1] and agreed.close_by.day == 19


def test_a_yes_to_another_question_reads_it_back_again(monkeypatch):
    lines, agreed = talk(monkeypatch, PAY, "I'll pay on Friday", "Yes", asked=llm.CHECK_IN)
    assert lines == [FRIDAY, FRIDAY] and agreed is None


def test_a_missing_day_is_asked_for(monkeypatch):
    lines, _ = talk(monkeypatch, PAY | {"By the end of this month": ("extension", "the end of this month")},
                    "I will pay", "By the end of this month")
    assert lines[0] == WHICH_DAY       # 31 December is past the latest date
    assert lines[1] == tickets.LATEST.format(day="Thursday 24 December", amount=5000)


def test_the_day_is_not_asked_for_when_the_voice_says_not_to_ask_for_money(monkeypatch):
    assert talk(monkeypatch, PAY, "I will pay", may_ask=False)[0] == [None]


def test_anything_else_is_left_to_the_reply_model(monkeypatch):
    assert talk(monkeypatch, PAY, "Who is this?") == ([None], None)


def test_every_type_the_model_can_choose_is_read_back_without_granting_anything():
    for kind in SPOKEN:
        if kind != NONE:
            line = read_back(kind, close_by(kind, "on Friday", MONDAY), MONDAY)
            assert line.endswith("Shall I note that?") and "{" not in line
    assert read_back("call_back", datetime(2026, 12, 14, 10, 30), MONDAY).startswith("We will call you today at 10:30 am.")
    for kind in ("extension", "smaller_instalments"):
        assert "A person will decide" in TYPES[kind].read


def test_the_goodbye_never_claims_a_ticket_that_was_not_saved():
    assert goodbye({"new": True, "number": 101}) == "Thank you. Your ticket number is 101. Goodbye."
    assert goodbye({"new": False, "number": 101}) == "Thank you. I have updated your ticket number 101. Goodbye."
    assert "could not save" in goodbye(None)


# ---- saving: the store fixture is in conftest.py ----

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


def test_a_silent_call_keeps_the_earlier_words(store):
    promise(store, "a", kind="no_outcome", words="I will see")
    assert promise(store, "b", kind="no_outcome", words="")["words"] == "I will see"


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


def test_the_greeting_mentions_the_ticket_they_agreed_to_last(store):
    assert store.agreed_ticket("Demo borrower") is None
    promise(store, "a"), promise(store, "b", kind="no_outcome")
    line = greeting(llm.GREETING, store.agreed_ticket("Demo borrower"), MONDAY)
    assert "You have an open ticket, number 101: pay by date, due Friday 18 December. Is this a good time" in line
    store.close_ticket(101)
    assert greeting(llm.GREETING, store.agreed_ticket("Demo borrower"), MONDAY) == llm.GREETING
