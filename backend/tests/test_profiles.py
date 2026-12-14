"""The made-up borrowers (lucent/profiles.py)."""
from dataclasses import replace

import pytest

from lucent import profiles
from lucent.profiles import BORROWERS, traits


def test_the_three_borrowers_and_their_traits():
    assert {b.borrower_id: traits(b) for b in BORROWERS} == {
        "priya": ["hni"], "rahul": ["unlikely"], "suresh": ["senior", "vulnerable"]}


def test_each_trait_starts_at_its_line():
    plain = replace(BORROWERS[1], age=59, broken_promises=1)
    assert traits(plain) == []
    assert traits(replace(plain, age=profiles.SENIOR_AGE)) == ["senior"]
    assert traits(replace(plain, broken_promises=profiles.UNLIKELY_BROKEN)) == ["unlikely"]


def test_every_greeting_says_it_is_ai_and_leaves_room_for_a_ticket():
    for b in BORROWERS:
        assert "assisted by AI" in b.greeting and "Is this a good time" in b.greeting and b.name in b.greeting


def test_seeding_twice_keeps_three_borrowers(store):
    assert store.borrowers() is None            # no table yet
    store.seed_borrowers()
    store.seed_borrowers()
    assert store.borrowers() == list(BORROWERS)


@pytest.fixture(autouse=True)
def hni_on(monkeypatch):
    """The HNI rules are switched off in the demo (14 Dec); these tests keep them working."""
    monkeypatch.setattr("lucent.profiles.HNI_ON", True)
