"""How a call ends (lucent/closing.py)."""
from datetime import date

import pytest

from lucent import closing

TODAY, LATEST = date(2026, 12, 13), date(2026, 12, 24)


def decide(label, day=None, **over):
    kw = dict(state="calm", vulnerable=False, asked=date(2026, 12, 18), offered=False, gentle_said=False,
              agreed_words=False, today=TODAY, latest=LATEST)
    return closing.decide(label, day, **{**kw, **over})


def test_yes_to_friday_and_a_date_in_range_are_confirmed():
    assert decide("yes")[:2] == ("confirm", date(2026, 12, 18))
    assert decide("date", LATEST)[:2] == ("confirm", LATEST)


def test_past_the_latest_date_it_is_offered_once_then_a_person():
    assert decide("date", date(2026, 12, 30))[:2] == ("lastdate", LATEST)
    assert decide("later")[0] == "lastdate"
    for label in ("later", "no"):
        assert decide(label, offered=True)[0] == "refused"


@pytest.mark.parametrize("state", ["angry", "distressed", "stressed", None])
def test_nothing_is_offered_or_agreed_unless_the_voice_is_calm(state):
    assert decide("later", state=state) is None and decide("yes", state=state) is None


def test_a_vulnerable_borrower_hears_no_date():
    assert decide("yes", vulnerable=True)[0] == "gentle"
    assert decide("yes", vulnerable=True, gentle_said=True)[0] == "refused"
    assert all("{date}" not in closing.TEXT[f"gentle_{lang}"] for lang in ("en", "hi"))


def test_no_date_on_record_means_no_offer_and_unknown_replies_change_nothing():
    assert decide("later", latest=None) is None and decide(None) is None and decide("no") is None


def test_the_fixed_lines_read_the_date_out():
    assert closing.spoken_date(LATEST, "en") == "24 December" and closing.spoken_date(LATEST, "hi") == "24 दिसंबर"
    assert closing.proposed("ask_date", TODAY, LATEST) == date(2026, 12, 18)


def test_no_deadline_while_the_action_ladder_says_slow_down():
    for action in ("slow down and empathise", "offer restructuring"):
        assert decide("later", action=action) is None
    assert decide("later", action="continue")[0] == "lastdate"


def test_the_graph_has_only_these_steps_and_a_handoff_goes_nowhere_else():
    edges = {(e.source, e.target) for e in closing.GRAPH.get_graph().edges}
    assert {t for s, t in edges if s == "hand_off"} == {"__end__"}
    assert {s for s, t in edges if t == "last_date"} == {"more_time"}
    assert decide("yes", handoff=True) is None
