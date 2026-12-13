"""How a call ends (lucent/closing.py)."""
from datetime import date

import pytest

from lucent import closing

TODAY, LATEST = date(2026, 12, 13), date(2026, 12, 24)


def decide(label, day=None, **over):
    kw = dict(state="calm", asked=date(2026, 12, 18), offered=False, today=TODAY, latest=LATEST)
    return closing.decide(label, day, **{**kw, **over})


def test_a_date_is_read_back_and_noted_only_after_a_yes():
    assert decide("yes")[:2] == ("readback", date(2026, 12, 18))
    assert decide("date", LATEST)[:2] == ("readback", LATEST)
    assert decide("yes", last="readback")[:2] == ("confirm", date(2026, 12, 18))
    assert decide("date", date(2026, 12, 18), last="readback")[:2] == ("confirm", date(2026, 12, 18))
    assert decide("date", date(2026, 12, 20), last="readback")[:2] == ("readback", date(2026, 12, 20))   # a new day


def test_the_last_question_takes_a_clear_yes_or_ends_the_call():
    assert decide("yes", last="final", asked=LATEST)[:2] == ("confirm", LATEST)
    for label in ("no", "later", "off_topic", "question_other"):
        assert decide(label, last="final", asked=LATEST)[0] == "bye"
    assert decide("yes", last="final", asked=LATEST, state="angry")[0] == "bye"
    assert decide("date", date(2027, 1, 9), last="final", asked=LATEST)[0] == "bye"      # past the latest date


def test_the_last_question_is_put_only_to_a_calm_voice_that_can_be_asked():
    def stalled(**over):
        kw = dict(state="calm", action="continue", latest=LATEST, today=TODAY)
        return closing.stalled(**{**kw, **over})

    assert stalled()[:2] == ("final", LATEST)
    for over in ({"state": "angry"}, {"state": None}, {"action": "slow down and empathise"}, {"latest": None}):
        assert stalled(**over)[0] == "bye"


def test_a_request_to_be_called_later_ends_the_call():
    assert decide("call_back", state="angry")[0] == "callback"


def test_past_the_latest_date_it_is_offered_once_then_a_person():
    assert decide("date", date(2026, 12, 30))[:2] == ("lastdate", LATEST)
    assert decide("later")[0] == "lastdate"
    for label in ("later", "no"):
        assert decide(label, offered=True)[0] == "refused"


@pytest.mark.parametrize("state", ["angry", "distressed", "stressed", None])
def test_nothing_is_offered_or_agreed_unless_the_voice_is_calm(state):
    assert decide("later", state=state) is None and decide("yes", state=state) is None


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


def test_the_screen_is_told_the_boxes_a_turn_went_through():
    path = []
    assert closing.decide("later", state="calm", asked=None, offered=False,
                          today=date(2026, 12, 13), latest=date(2026, 12, 24), path=path)[0] == "lastdate"
    assert path == ["listen", "more_time", "last_date"]
