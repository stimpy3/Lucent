"""The two rule states and the strength shown for them."""
from hypothesis import given, settings
from hypothesis import strategies as st

from lucent.brief_states import BASELINE_S, BriefStates

AV = st.floats(-1, 1)
SECONDS = st.lists(st.tuples(AV, AV, st.floats(-60, -5)), min_size=1, max_size=12)


def call(*seconds):
    """A normal of arousal 0 and -20 dB, then these seconds, all calm to the model."""
    brief = BriefStates()
    for _ in range(BASELINE_S):
        brief.step("calm", 0.0, 0.2, -20.0)
    return brief, [brief.step("calm", *s)["state"] for s in seconds][-1]


@settings(deadline=None)
@given(SECONDS)
def test_a_rule_fires_exactly_when_its_strength_reaches_half(seconds):
    brief, state = call(*seconds)
    scores = brief.strengths()
    assert all(s is None or 0 <= s <= 1 for s in scores.values())
    if state != "calm":
        assert scores[state] >= 0.5
    else:                       # 0.5 itself can be a 0.4998 rounded up
        assert all(s is None or s <= 0.5 for s in scores.values())


def test_strength_grows_towards_the_threshold():
    at = [call(*[(arousal, -0.5, -20.0)] * 3) for arousal in (0.0, 0.075, 0.16, 0.4)]
    assert [b.strengths()["stressed"] for b, _ in at] == [0.0, 0.25, 0.533, 1.0]
    assert [state for _, state in at] == ["calm", "calm", "stressed", "stressed"]


def test_no_strength_until_their_normal_is_known():
    brief = BriefStates()
    for _ in range(BASELINE_S):
        brief.step("calm", 0.9, -0.9, -20.0)
        assert brief.strengths() == {"stressed": None, "resigned": None}
