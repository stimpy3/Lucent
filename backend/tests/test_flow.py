"""The ticket conversation as a graph (lucent/flow.py). What Ava says in each case is in test_tickets.py."""
from datetime import datetime

import pytest
from langsmith import utils

from lucent import llm, tickets
from lucent.flow import GRAPH, Closing

EDGES = {
    "__start__": {"listen"},
    "listen": {"agreed", "read_again", "not_noted", "sort"},
    "sort": {"talk", "ask_day", "last_date", "read_back", "offer_person"},
    "agreed": {"__end__"}, "read_again": {"__end__"}, "not_noted": {"__end__"},
    "talk": {"__end__"}, "ask_day": {"__end__"}, "last_date": {"__end__"}, "read_back": {"__end__"}, "offer_person": {"__end__"},
}


def test_the_graph_has_only_these_steps():
    edges = {}
    for edge in GRAPH.get_graph().edges:
        edges.setdefault(edge.source, set()).add(edge.target)
    assert edges == EDGES      # so there is no box that hands off


MONDAY = datetime(2026, 12, 14, 10)        # so the latest date is Thursday 24 December
OFFER = "The latest date I can offer is Thursday 24 December. You would pay 5,000 rupees by then. Shall I note that?"
ASK_EXTENSION = "You are asking for more time. A person will decide, and answer you by Wednesday 16 December. " \
                "Shall I note that?"
SORTED = {"next month": ("promise", "next month"), "more time": ("extension", ""),
          "one more week": ("extension", "one more week"), "on Friday": ("promise", "on Friday"),
          "in two weeks": ("promise", "in two weeks"),
          "I will pay": ("promise", "")}


def talk(monkeypatch, *said, may_offer_date=True):
    """Says each thing in turn -> Ava's lines, and what was agreed at the end."""
    monkeypatch.setattr(tickets, "sort", lambda text, asked="": SORTED.get(text, ("none", "")))
    closing, lines, line, agreed = Closing(), [], "Hello?", None
    for text in said:
        line, agreed = closing.hear(text, line, True, MONDAY, may_offer_date=may_offer_date)
        lines.append(line)
    return lines, agreed


@pytest.mark.parametrize("said", ["next month", "more time", "in two weeks"])
def test_wanting_longer_hears_the_latest_date_and_a_yes_takes_it(monkeypatch, said):
    lines, agreed = talk(monkeypatch, said, "Yes")
    assert lines == [OFFER, None]
    assert (agreed.kind, agreed.said, agreed.close_by) == ("promise", said, datetime(2026, 12, 24, 23, 59))


def test_a_no_to_the_latest_date_asks_for_an_extension(monkeypatch):
    lines, agreed = talk(monkeypatch, "next month", "No", "Yes")
    assert lines == [OFFER, ASK_EXTENSION, None]
    assert (agreed.kind, agreed.said) == ("extension", "next month")


def test_the_latest_date_is_offered_once(monkeypatch):
    lines, agreed = talk(monkeypatch, "next month", "in two weeks", "Yes")
    assert lines == [OFFER, ASK_EXTENSION, None] and agreed.kind == "extension"


@pytest.mark.parametrize("said", ["next month", "more time"])
def test_no_date_is_offered_unless_the_action_is_to_carry_on(monkeypatch, said):
    assert talk(monkeypatch, said, may_offer_date=False)[0] == [ASK_EXTENSION]


def test_more_time_up_to_a_day_inside_the_latest_date_is_a_pay_date(monkeypatch):
    lines, agreed = talk(monkeypatch, "one more week", "Yes")
    assert lines[0] == "You will pay 5,000 rupees by Monday 21 December. Shall I note that?" and agreed.kind == "promise"


def test_a_pay_date_inside_the_latest_date_is_only_read_back(monkeypatch):
    assert talk(monkeypatch, "on Friday")[0] == ["You will pay 5,000 rupees by Friday 18 December. Shall I note that?"]


PERSON = "Someone from our team can call you by tomorrow to talk this through. Shall I note that?"
SMALL_TALK = ["hello", "who is this", "how much", "hmm"]


def test_four_replies_of_small_talk_offer_a_person_and_a_yes_takes_it(monkeypatch):
    lines, agreed = talk(monkeypatch, *SMALL_TALK, "Yes")
    assert lines == [None, None, None, PERSON, None]
    assert (agreed.kind, agreed.close_by) == ("person", datetime(2026, 12, 15, 19))


def test_a_person_is_offered_once_and_a_no_drops_it(monkeypatch):
    lines, agreed = talk(monkeypatch, *SMALL_TALK, "No", *SMALL_TALK, *SMALL_TALK)
    assert lines.count(PERSON) == 1 and lines[4] == tickets.NOT_NOTED and agreed is None


def test_a_new_step_starts_the_count_again(monkeypatch):
    lines, _ = talk(monkeypatch, "hello", "who is this", "how much", "on Friday", "hmm", "so", "well", "um")
    assert lines.index(PERSON) == 7            # the 4th reply after the read-back


def test_asking_for_the_day_over_and_over_is_going_nowhere(monkeypatch):
    lines, _ = talk(monkeypatch, *["I will pay"] * 5)
    assert lines == [tickets.WHICH_DAY] * 4 + [PERSON]     # the first asking was a new step


def test_an_unreachable_model_is_still_reported(monkeypatch):
    def unreachable(said, asked=""):
        raise llm.ReplyError("Ollama is not answering")

    monkeypatch.setattr(tickets, "sort", unreachable)
    with pytest.raises(llm.ReplyError):
        Closing().hear("I will pay on Friday", "Hello?", True, datetime(2026, 12, 14, 10))


def test_the_words_are_never_traced():
    assert not utils.tracing_is_enabled()


def test_the_amount_read_back_is_the_borrowers(monkeypatch):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", "on Friday"))
    line, _ = Closing(16800).hear("I will pay on Friday", "Hello?", True, datetime(2026, 12, 14, 10))
    assert line == "You will pay 16,800 rupees by Friday 18 December. Shall I note that?"


@pytest.mark.parametrize("days, latest", [(10, "Thursday 24 December"), (5, "Saturday 19 December")])
def test_the_latest_date_can_be_nearer(monkeypatch, days, latest):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", "next month"))
    line, _ = Closing(16800, days).hear("I will pay next month", "Hello?", True, datetime(2026, 12, 14, 10),
                                         may_offer_date=True)
    assert latest in line
