from lucent.credibility import score


def test_calm_scores_higher_than_giving_up():
    assert score({"calm": 10})["score"] == 0.7
    low = score({"calm": 5, "resigned": 5})
    assert low == {"score": 0.3, "reasons": ["-20 sounded possibly giving up"]}


def test_stressed_angry_and_a_low_yes():
    assert score({"stressed": 4, "angry": 4, "calm": 2}, low_yes=True)["score"] == 0.1


def test_a_second_or_two_does_not_count():
    assert score({"angry": 2, "distressed": 2, "calm": 6})["score"] == 0.5


def test_no_score_when_distressed_locked_or_barely_heard():
    assert score({"distressed": 3})["score"] is None
    assert score({"calm": 9}, locked=True)["score"] is None
    assert score({"calm": 2})["score"] is None
