"""The backend API (api/app.py), with a stand-in model."""
import io

import numpy as np
import pytest
from api.sessions import Session
import soundfile as sf
from fastapi.testclient import TestClient

from api.app import create_app
from lucent.pipeline import SR, Detector


def detector(p=(0.9, 0.05, 0.05)):
    det = Detector.__new__(Detector)
    det.m, det.name, det.dev, det.encoder = 1.0, "stand-in", "cpu", "stand-in"
    det.infer = lambda window, n_new, hidden: (np.array(p), None, None)
    return det


def audio(seconds=1, amplitude=0.2):
    t = np.arange(int(0.7 * SR)) / SR
    one = np.concatenate([amplitude * np.sin(2 * np.pi * 300 * t), np.zeros(SR - len(t))])
    return np.tile(one, seconds).astype("<f4").tobytes()


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(detector(), runs_dir=tmp_path)) as c:
        c.runs = tmp_path
        yield c


def start(client, **params):
    return client.post("/calls", params=params).json()["id"]


def send(client, call, body):
    return client.post(f"/calls/{call}/audio", content=body)


def test_health(client):
    assert client.get("/health").json() == {"ok": True, "engine": "stand-in", "device": "cpu", "m": 1.0,
                                            "encoder": "stand-in", "gru": False, "tagger": False,
                                            "recognizer": None, "voice": None}


def test_two_calls_do_not_share_a_latch(client):
    a, b = start(client), start(client)
    assert send(client, a, audio(10, amplitude=1.0)).json()["records"][-1]["latched"]   # clipped throughout
    assert not send(client, b, audio()).json()["records"][-1]["latched"]


def test_a_vulnerable_call_is_never_pushed(client):
    call = start(client, vulnerable=True, pushy=True)
    records = send(client, call, audio(6)).json()["records"]
    assert all(r["action"] != "push for payment today" for r in records)


def test_pressure_can_be_asked_for_and_withdrawn(client):
    call = start(client)
    client.post(f"/calls/{call}/mode", json={"pressure": True})
    assert send(client, call, audio(5)).json()["records"][-1]["action"] == "push for payment today"
    client.post(f"/calls/{call}/mode", json={"pressure": False})
    assert send(client, call, audio()).json()["records"][-1]["action"] == "continue"


def test_bad_input_has_one_error_shape(client):
    call = start(client)
    nan = np.full(SR, np.nan, "<f4").tobytes()
    for response in (send(client, call, b"123"), send(client, call, nan), send(client, "nope", audio()),
                     client.post(f"/calls/{call}/mode", json={"pressure": "lots"}), client.get("/nothing")):
        assert response.status_code in (400, 404, 422)
        assert set(response.json()) == {"error"}


def test_a_stopped_call_is_gone(client):
    call = start(client)
    client.post(f"/calls/{call}/stop")
    assert send(client, call, audio()).status_code == 404


def wav(seconds=2):
    buffer = io.BytesIO()
    sf.write(buffer, np.frombuffer(audio(seconds), "<f4"), SR, format="WAV")
    return buffer.getvalue()


def test_an_uploaded_file_becomes_the_live_source(client):
    assert client.get("/audio").status_code == 404
    assert client.post("/audio", content=wav()).status_code == 200
    assert client.get("/audio").content.startswith(b"RIFF")
    assert client.post("/audio", content=b"not audio").status_code == 400


def test_restricted_audio_is_refused(client):
    response = client.post("/audio", params={"name": "BhavVani_12.wav"}, content=wav())
    assert response.status_code == 400 and "never" in response.json()["error"]


def test_a_live_run_saves_no_audio_unless_asked(client):
    client.post("/audio", content=wav(1))
    client.post("/start")
    client.post("/stop")
    assert list(client.runs.glob("*.json")) and not list(client.runs.glob("*.wav"))


def test_collector_tone(tmp_path):
    for p, tone in (((0.05, 0.9, 0.05), "pressuring"), ((0.9, 0.05, 0.05), "respectful")):
        with TestClient(create_app(detector(p), runs_dir=tmp_path)) as c:
            assert c.post("/collector/tone", content=wav(4)).json()["tone"] == tone


class Hears:
    """Stand-in speech recogniser."""

    def __init__(self, text):
        self.heard, self.said = [], text

    def text(self, audio, lang):
        self.heard.append((len(audio) / SR, lang))
        return self.said


def talk(tmp_path, recognizer, **params):
    """Two seconds of speech, then quiet to end the turn; returns (client, call id, records)."""
    c = TestClient(create_app(detector(), runs_dir=tmp_path, recognizer=recognizer))
    call = start(c, **params)
    records = send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes()).json()["records"]
    return c, call, records


def test_ava_replies_to_a_finished_turn(tmp_path):
    ears = Hears("I have no money this month")
    c, call, _ = talk(tmp_path, ears)
    reply = c.post(f"/calls/{call}/reply", params={"lang": "en"}).json()
    assert reply["line"] == "restructure_en" and reply["text"] == ears.said and reply["intent"] == "cant_pay"
    assert ears.heard == [(2.0, "en")]
    assert c.post(f"/calls/{call}/reply").json()["line"] is None      # the same turn is answered once


def test_words_never_reach_the_safety_path(tmp_path):
    runs = []
    for ears in (None, Hears("I am in terrible distress, help me")):
        c, call, records = talk(tmp_path, ears)
        c.post(f"/calls/{call}/reply")
        records += send(c, call, audio(3)).json()["records"]
        runs.append([{k: v for k, v in r.items() if k not in ("ms", "trace")} for r in records])
    assert runs[0] == runs[1]


def test_without_a_recognizer_the_reply_says_so(tmp_path):
    c, call, _ = talk(tmp_path, None)
    response = c.post(f"/calls/{call}/reply")
    assert response.status_code == 503 and "recognition" in response.json()["error"]


def test_a_locked_call_is_answered_with_a_handoff(tmp_path):
    c, call, _ = talk(tmp_path, Hears("yes"))
    c.post(f"/calls/{call}/reply")
    send(c, call, audio(10, amplitude=1.0))             # a long stretch of clipped audio
    assert c.post(f"/calls/{call}/reply", params={"lang": "hi"}).json()["line"] == "handoff_hi"
    assert c.post(f"/calls/{call}/reply").json()["line"] is None      # said once


PROMISE = {"id": "PTP-109", "borrowerId": "sharma", "amount": 5000, "due": "2026-12-14", "status": "open",
           "words": "Friday", "recordedBy": "Jordan", "callId": "C-1", "second": 4, "state": "calm", "excerpt": []}


def test_promises_survive_a_restart(tmp_path):
    for status in ("open", "kept"):
        with TestClient(create_app(detector(), runs_dir=tmp_path, store=tmp_path / "promises.json")) as c:
            assert c.post("/promises", json={**PROMISE, "status": status}).status_code == 200
    with TestClient(create_app(detector(), runs_dir=tmp_path, store=tmp_path / "promises.json")) as c:
        assert [p["status"] for p in c.get("/promises").json()] == ["kept"]
        assert c.post("/promises", json={"id": "x"}).status_code == 422


def test_bad_audio_takes_pressure_away_from_ava_at_once(tmp_path):
    c, call, _ = talk(tmp_path, Hears("yes"))
    c.post(f"/calls/{call}/mode", json={"pressure": True})
    send(c, call, audio(10, amplitude=1.0 / 5))
    send(c, call, audio(2, amplitude=1.0))               # clipped: skipped, not locked
    answer = c.post(f"/calls/{call}/reply").json()
    assert not answer.get("handoff") and not (answer.get("line") or "").startswith("push")


class Speaks:
    name = "Stand-in"

    def chat(self, messages):
        self.sent = messages
        return "I am sorry to hear that. Would a later date help?"

    def speech(self, text, lang, keep=False):
        return b"RIFF"


def test_ava_words_and_speaks_the_move(tmp_path):
    voice = Speaks()
    c = TestClient(create_app(detector(), runs_dir=tmp_path, recognizer=Hears("I have no money"), voice=voice))
    call = start(c)
    opening = c.post(f"/calls/{call}/open", params={"lang": "en"}).json()
    assert opening["line"] == "open_en" and opening["audio"] and opening["worded_by"] == "fixed line"
    send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes())
    reply = c.post(f"/calls/{call}/reply", params={"lang": "en"}).json()
    assert reply["line"] == "restructure_en" and reply["say"].startswith("I am sorry") and reply["audio"]
    assert voice.sent[-1] == {"role": "user", "content": "I have no money"}


class Judges(Speaks):
    """Judges every reply with `label`; words Ava's lines as Speaks does."""
    label = "off_topic"

    def chat(self, messages):
        if messages[0]["content"].startswith("A lender's caller"):
            return self.label
        return super().chat(messages)


def test_dodges_show_the_flag_and_change_nothing_else(tmp_path):
    voice = Judges()
    c = TestClient(create_app(detector(), runs_dir=tmp_path, recognizer=Hears("nice weather"), voice=voice))
    call = start(c)
    c.post(f"/calls/{call}/open", params={"lang": "en"})

    def turn(label):
        voice.label = label
        send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes())
        return c.post(f"/calls/{call}/reply", params={"lang": "en"}).json()

    first = turn("question_amount")              # a first question is not a dodge, and is ticked off
    assert first["evading"] is None and first["explained"] == ["the amount"]
    assert turn("repeat")["evading"] is None    # one request to repeat does not raise the flag
    assert turn("off_topic")["evading"] is None
    third = turn("question_amount")              # asked again after Ava answered it: the 4th stuck reply: the 4th stuck reply
    assert third["evading"] == {"question": "when they will pay (by Friday?)", "why": [
        "asked Ava to say it again", "talked about something else",
        "asked the amount again, after Ava had answered"]}
    assert third["line"] == "handoff_en" and third["handoff"]


def closing_call(tmp_path, label, day="none", **params):
    """A call whose replies are all judged `label`; returns a function that takes one borrower turn."""
    from datetime import date

    class Dates(Judges):
        def chat(self, messages):
            if messages[0]["content"].startswith("Today is"):
                return day
            return super().chat(messages)

    voice = Dates()
    voice.label = label
    c = TestClient(create_app(detector(), runs_dir=tmp_path, recognizer=Hears("words"), voice=voice,
                              today=lambda: date(2026, 12, 13)))
    call = start(c, **params)
    c.post(f"/calls/{call}/open", params={"lang": "en"})

    def turn():
        send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes())
        return c.post(f"/calls/{call}/reply", params={"lang": "en"}).json()

    turn.voice = voice
    return turn


def test_an_agreed_date_ends_the_call_with_a_report(tmp_path):
    turn = closing_call(tmp_path, "date", "2026-12-20")
    last = turn()
    assert last["line"] == "confirm_en" and "20 December" in last["say"] and last["ended"]
    assert last["report"]["agreed_date"] == "2026-12-20" and last["report"]["outcome"] == "agreed to pay"
    assert turn()["line"] is None                       # nothing more is said


def test_a_date_past_the_limit_gets_the_latest_date_then_a_person(tmp_path):
    turn = closing_call(tmp_path, "date", "2027-01-15")
    first = turn()
    assert first["line"] == "lastdate_en" and "24 December" in first["say"] and not first["handoff"]
    second = turn()
    assert second["line"] == "refused_en" and second["handoff"]
    assert second["report"]["agreed_date"] is None and "refused" in second["report"]["outcome"]


@pytest.mark.parametrize("label", ["question_other", "date", "question_amount"])
def test_four_replies_that_go_nowhere_hand_off(tmp_path, label):
    turn = closing_call(tmp_path, label)                # "date" with no day in it: "at what date?"
    for _ in range(3):
        assert not turn()["handoff"]
    fourth = turn()
    assert fourth["line"] == "handoff_en" and fourth["handoff"]
    assert "4 replies" in fourth["report"]["outcome"]


def test_a_new_step_starts_the_count_again(tmp_path):
    turn = closing_call(tmp_path, "question_other")
    assert not any(turn()["handoff"] for _ in range(3))
    turn.voice.label = "later"                          # moves on to the latest date
    assert turn()["line"] == "lastdate_en"
    turn.voice.label = "question_other"
    assert [turn()["handoff"] for _ in range(4)] == [False, False, False, True]


def test_a_yes_in_a_low_voice_is_noted_and_changes_nothing_else():
    s = Session(None, False, {}, False)
    assert s.words_and_voice(True) is None              # sounded fine
    s.low = "possibly resigned"
    assert s.words_and_voice(False) is None and s.words_and_voice(True) is None      # no yes, and it is used up
    s.low = "distressed"
    assert "distressed" in s.words_and_voice(True) and s.mismatch and s.dialog.handed is False


def test_a_yes_to_the_gentle_question_is_read_by_the_model(tmp_path):
    turn = closing_call(tmp_path, "yes", vulnerable=True)       # "words": no keyword says yes
    assert turn()["line"] == "gentle_en"
    second = turn()
    assert second["line"] == "refused_en" and second["handoff"]


def test_talk_after_a_softer_question_is_neither_a_refusal_nor_a_dodge():
    s = Session(None, False, {}, False)
    s.asked_line("empathise_en", "What happened?", "model")
    assert s.question == "What happened?" and s.soft == ("date", "later")
    s.asked_line("repeat_en", "Say that again?", "model")       # the question stays open
    assert s.soft == ("date", "later")
    s.asked_line("ask_date_en", "When can you pay?", "model")
    assert s.soft is None


def test_a_vulnerable_borrower_gets_the_gentle_line(tmp_path):
    reply = closing_call(tmp_path, "yes", vulnerable=True)()
    assert reply["line"] == "gentle_en" and "24" not in reply["say"] and not reply["ended"]
