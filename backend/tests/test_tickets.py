"""Ticket types, closing dates, and what is done with the model's answer. How well the model sorts is
measured separately: python -m tests.ticket_sentences"""
from datetime import datetime

import pytest

from lucent import llm
from lucent.tickets import NONE, SPOKEN, TYPES, close_by, sort, when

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
