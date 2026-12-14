"""Talking over Ava, from the audio to her next line (docs/SPEC-barge-in.md). Stand-in model, no network.
The counting rule itself is in test_matrix.py and test_matrix_rules.py."""
from types import SimpleNamespace

import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.ava import Ava
from lucent import llm, tickets
from lucent.matrix import TALK_OVER_S
from lucent.model import SR, Detector
from lucent.pipeline import Call
from test_api import Hears, Notebook, Says, audio, detector, send, start
from test_ava import Voice

PUSH = "push for payment today"
QUIET = np.zeros(2 * SR, "<f4").tobytes()
CALM = (0.9, 0.05, 0.05)


@pytest.fixture(autouse=True)
def no_models(monkeypatch):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("none", ""))
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "I see.")


# ---- the pipeline: what counts as talking over ----

def second(tenths, amplitude=0.2):
    """One second of audio, voiced for the first `tenths` tenths of it."""
    x = np.zeros(SR, np.float32)
    x[:tenths * SR // 10] = amplitude
    return x


def a_call(**kwargs):
    det = Detector.__new__(Detector)
    det.m = 1.0
    det.infer = lambda window, n_new, hidden: (np.array(CALM), None, None)
    call = Call(det, **kwargs)
    call.feed(np.zeros(SR, np.float32))     # a quiet second first, so a steady tone stays above the noise floor
    return call


def feed(call, *seconds, requested=None):
    return [record for s in seconds for record in call.feed(s, requested)]


def counted(records):
    return [r["talk_over"] for r in records if "talk_over" in r]


@pytest.mark.parametrize("heard, counts", [
    ([10], True), ([5, 5], True), ([3, 3, 4], True), ([7, 7], True),
    ([9], False), ([5, 4], False), ([2, 2, 2], False), ([1, 1, 1], False),
    ([0, 0, 10], True),             # they took a moment: the third second is still inside the window
    ([0, 0, 0, 10], False),         # too late: that is an ordinary turn
    ([5, 0, 0, 5], False),
])
def test_a_cut_counts_on_one_second_of_speech_within_three(heard, counts):
    call = a_call()
    call.interrupted(1.0)
    assert counted(feed(call, *[second(n) for n in heard])) == ([1] if counts else [])


def test_one_cut_is_counted_once_however_long_they_talk():
    call = a_call()
    call.interrupted(1.0)
    assert counted(feed(call, *[second(10)] * 8)) == [1]


def test_speech_with_no_cut_is_never_a_talk_over():
    assert counted(feed(a_call(), *[second(10)] * 8)) == []


def test_each_cut_is_judged_on_its_own_speech():
    call = a_call()
    call.interrupted(1.0)
    first = feed(call, second(5))
    call.interrupted(2.0)                   # cut again before reaching a second: what came before is forgotten
    assert counted(first + feed(call, second(5))) == []
    assert counted(feed(call, second(5))) == [1]


def test_clipped_audio_after_a_cut_is_not_counted_as_speech():
    call = a_call()
    call.interrupted(1.0)
    records = feed(call, *[second(10, amplitude=1.0)] * 3)
    assert all(r["skipped"] == "poor audio" for r in records) and counted(records + feed(call, second(10))) == []


def test_a_sneeze_after_a_cut_is_not_counted(monkeypatch):
    monkeypatch.setitem(__import__("lucent.pipeline").pipeline.SKIP_SOUNDS, "sneeze", 0.5)
    tagger = SimpleNamespace(scores=lambda w: {"crying": 0.0, "sneeze": 0.9, "sniff": 0.0}, heard=lambda s: [])
    call = a_call(tagger=tagger)
    call.interrupted(1.0)
    assert counted(feed(call, *[second(10)] * 3)) == []


def test_two_counted_cuts_take_the_push_out_of_that_same_second():
    call = a_call()
    before = feed(call, *[second(7)] * 8, requested=PUSH)[-1]
    assert before["action"] == PUSH and "easing" not in before
    call.interrupted(8.0)
    feed(call, second(10), requested=PUSH)
    call.interrupted(9.0)
    record, = feed(call, second(10), requested=PUSH)
    assert record["talk_over"] == 2 and record["easing"] and record["tone"]["id"] == "let_finish"
    assert PUSH not in record["allowed"] and record["action"] != PUSH and not record["latched"]


def test_easing_is_still_shown_on_silent_seconds():
    call = a_call()
    for at in (1.0, 2.0):
        call.interrupted(at)
        feed(call, second(10))
    record, = feed(call, second(0))
    assert record["easing"] and record["tone"]["id"] == "let_finish" and not record["speech"]


def test_talking_over_during_the_warm_up_counts():
    call = a_call(warmup=2)
    for at in (1.0, 2.0):
        call.interrupted(at)
        records = feed(call, second(10))
    assert records[0]["warming"] and records[0]["talk_over"] == 2 and records[0]["easing"]


def test_talking_over_does_not_change_the_voice_scores():
    plain, cut = a_call(), a_call()
    a, b = [], []
    for at in range(4):
        cut.interrupted(float(at))
        a += feed(plain, second(10))
        b += feed(cut, second(10))
    for x, y in zip(a, b):
        for key in ("p", "scores", "reading", "arousal", "valence"):
            assert x[key] == y[key]


# ---- the API ----

@pytest.fixture
def clock(monkeypatch):
    """The call's clock, moved by hand."""
    now = [1000.0]
    monkeypatch.setattr("api.sessions.time", SimpleNamespace(monotonic=lambda: now[0]))
    return now


def cut_in(client, call, seconds=2):
    """The screen cut the agent off, then the borrower spoke, then paused."""
    assert client.post(f"/calls/{call}/interrupted").json() == {}
    return send(client, call, audio(seconds) + QUIET).json()["records"]


@pytest.mark.parametrize("apart, eases", [(TALK_OVER_S - 1, True), (TALK_OVER_S + 1, False)])
def test_the_sixty_seconds_are_measured_on_the_calls_clock(clock, apart, eases):
    client = TestClient(create_app(detector()))
    call = start(client)
    cut_in(client, call)
    clock[0] += apart
    records = cut_in(client, call)
    assert counted(records) == [2] and any(r.get("easing") for r in records) == eases


def test_one_callers_interruptions_do_not_reach_another_call():
    client = TestClient(create_app(detector()))
    noisy, quiet = start(client), start(client, pushy=True)
    cut_in(client, noisy), cut_in(client, noisy)
    records = send(client, quiet, audio(8)).json()["records"]
    assert not any("talk_over" in r or "easing" in r for r in records) and records[-1]["action"] == PUSH


def test_the_report_of_a_cut_is_refused_once_the_call_is_over():
    client = TestClient(create_app(detector()))
    call = start(client)
    client.post(f"/calls/{call}/stop")
    assert client.post(f"/calls/{call}/interrupted").status_code == 404


def test_interrupting_a_locked_call_changes_nothing():
    client = TestClient(create_app(detector()))
    call = start(client)
    client.post(f"/calls/{call}/handoff", json={})
    records = cut_in(client, call) + cut_in(client, call)
    assert all(r["latched"] and r["tone"] is None and "easing" not in r for r in records)


def test_talking_over_never_locks_or_makes_a_ticket():
    book = Notebook()
    client = TestClient(create_app(detector(), store=book))
    call = start(client, save=True)
    records = [r for _ in range(6) for r in cut_in(client, call)]
    assert counted(records) == [1, 2, 3, 4, 5, 6] and not any(r["latched"] for r in records) and not book.made


def test_each_counted_talk_over_is_saved_as_a_system_line():
    book = Notebook()
    client = TestClient(create_app(detector(), store=book))
    call = start(client, save=True)
    cut_in(client, call), cut_in(client, call)
    client.post(f"/calls/{call}/interrupted")           # a cough: nothing follows it
    send(client, call, QUIET)
    said = [v[2:] for (_, _, table), v in book.written if table == "transcript_line"]
    assert said.count(("sys", "Talked over Ava")) == 2


# ---- what Ava says next ----

def eased_offline(recognizer, **params):
    """An offline call, talked over twice -> (client, call id), with the turn still to be answered."""
    client = TestClient(create_app(detector(), recognizer=recognizer))
    call = start(client, pushy=True, **params)
    send(client, call, audio(8) + QUIET)
    client.post(f"/calls/{call}/reply")
    cut_in(client, call), cut_in(client, call)
    return client, call


def test_offline_ava_is_told_to_let_them_finish(monkeypatch):
    tones = []
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: tones.append(tone) or "Go on.")
    client, call = eased_offline(Hears("hello"))
    answer = client.post(f"/calls/{call}/reply").json()
    assert answer["tone"]["id"] == "let_finish" and tones[-1] == "slower, let them finish, do not ask for money"
    assert answer["change"].startswith("Tone: slower, let them finish")


def test_offline_ava_does_not_ask_for_a_day_after_two_talk_overs(monkeypatch):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", ""))       # will pay, no day yet
    client, call = eased_offline(Hears("I will pay"))
    assert client.post(f"/calls/{call}/reply").json()["line"] != tickets.WHICH_DAY


def test_offline_ava_offers_no_latest_date_after_two_talk_overs(monkeypatch):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", "next month"))
    client, call = eased_offline(Says("hello", "I can pay next month"))
    assert not client.post(f"/calls/{call}/reply").json()["line"].startswith("The latest date I can offer")


def test_offline_ava_does_not_speak_urgency_after_two_talk_overs(monkeypatch):
    client, call = eased_offline(Hears("hello"))
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "Please pay today.")
    assert client.post(f"/calls/{call}/reply").json()["line"] != "Please pay today."


def sarvam(voice):
    client = TestClient(create_app(detector(), store=None, ava=Ava(voice)))
    call = client.post("/calls", params={"lang": "en"}).json()["id"]
    client.post(f"/calls/{call}/mode", json={"pressure": True})
    send(client, call, audio(8) + QUIET)
    return client, call


def test_sarvam_ava_does_not_push_after_two_talk_overs():
    client, call = sarvam(Voice(("let me think", "off_topic"), ("let me think", "off_topic")))
    assert client.post(f"/calls/{call}/reply").json()["flow"]["line"] == "push"
    cut_in(client, call), cut_in(client, call)
    answer = client.post(f"/calls/{call}/reply").json()
    assert answer["flow"]["line"] != "push" and answer["tone"]["id"] == "let_finish" and not answer["latched"]


def test_sarvam_ava_offers_no_latest_date_after_two_talk_overs():
    client, call = sarvam(Voice(("give me more time", "later")))
    cut_in(client, call), cut_in(client, call)
    assert client.post(f"/calls/{call}/reply").json()["flow"]["line"] not in ("lastdate", "final", "push")


def test_sarvam_ava_does_not_ask_when_they_can_pay_after_two_talk_overs():
    client, call = sarvam(Voice(("I cannot pay", "no"), ("yes", "yes")))
    client.post(f"/calls/{call}/mode", json={"pressure": False})
    assert client.post(f"/calls/{call}/reply").json()["flow"]["line"] == "restructure"
    cut_in(client, call), cut_in(client, call)
    answer = client.post(f"/calls/{call}/reply").json()
    assert answer["flow"]["line"] == "thank" and answer["flow"]["path"][-1] == "keep_line" and not answer["latched"]


def test_a_date_they_give_is_still_read_back_while_easing():
    """Easing closes pressure; it does not stop the borrower making their own promise."""
    client, call = sarvam(Voice(("on Friday", "date")))
    cut_in(client, call), cut_in(client, call)
    answer = client.post(f"/calls/{call}/reply").json()
    assert answer["flow"]["line"] == "readback" and not answer["latched"]
