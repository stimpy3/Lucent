"""The backend API (api/app.py), with a stand-in model."""
import base64

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.sessions import Sessions
from lucent import llm
from lucent.model import SR, Detector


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
def client():
    return TestClient(create_app(detector()))


def start(client, **params):
    return client.post("/calls", params=params).json()["id"]


def send(client, call, body):
    return client.post(f"/calls/{call}/audio", content=body)


def test_health(client):
    assert client.get("/health").json() == {"engine": "stand-in", "encoder": "stand-in", "device": "cpu", "m": 1.0,
                                            "gru": False, "tagger": False, "recognizer": None}


def test_two_calls_do_not_share_a_latch(client):
    a, b = start(client), start(client)
    assert send(client, a, audio(10, amplitude=1.0)).json()["records"][-1]["latched"]   # clipped throughout
    assert not send(client, b, audio()).json()["records"][-1]["latched"]


def test_a_vulnerable_call_is_never_pushed(client):
    call = start(client, vulnerable=True, pushy=True)
    records = send(client, call, audio(6)).json()["records"]
    assert all(r["action"] != "push for payment today" for r in records)


def test_bad_audio_takes_pressure_away_at_once(client):
    call = start(client, pushy=True)
    before = send(client, call, audio(10)).json()["records"][-1]
    after = send(client, call, audio(2, amplitude=1.0)).json()["records"][-1]       # clipped: skipped, not locked
    assert "push for payment today" in before["allowed"]
    assert "push for payment today" not in after["allowed"] and not after["latched"]


def test_bad_input_has_one_error_shape(client):
    call = start(client)
    nan = np.full(SR, np.nan, "<f4").tobytes()
    for response in (send(client, call, b"123"), send(client, call, nan), send(client, "nope", audio()),
                     client.get("/nothing")):
        assert response.status_code in (400, 404)
        assert set(response.json()) == {"error"}


def test_the_matrix_screen_gets_its_rows_and_can_run_them(client):
    assert len(client.get("/matrix").json()["tones"]) == 10
    seconds = client.post("/matrix/run", json={"inputs": ["angry", "distressed", "distressed"]}).json()["seconds"]
    assert [s["latched"] for s in seconds] == [False, False, True]


def test_a_stopped_call_is_gone(client):
    call = start(client)
    client.post(f"/calls/{call}/stop")
    assert send(client, call, audio()).status_code == 404


class Hears:
    """Stand-in speech recogniser."""

    def __init__(self, text):
        self.said = text

    def text(self, audio):
        return self.said


def say(recognizer, history=()):
    body = {"audio": base64.b64encode(audio(1)).decode(), "history": list(history)}
    return TestClient(create_app(detector(), recognizer=recognizer)).post("/talk", json=body)


def test_talk_sends_the_words_and_history_to_the_model(monkeypatch):
    sent = []
    monkeypatch.setattr(llm, "reply", lambda history: sent.append(history) or "Friday is fine.")
    before = [{"role": "assistant", "content": "When can you pay?"}]
    assert say(Hears("On Friday"), before).json() == {"text": "On Friday", "reply": "Friday is fine."}
    assert sent == [[*before, {"role": "user", "content": "On Friday"}]]


def test_talk_says_when_ollama_is_not_running(monkeypatch):
    def refuse(*args, **kwargs):
        raise httpx.ConnectError("refused")
    monkeypatch.setattr(httpx, "post", refuse)
    response = say(Hears("hello"))
    assert response.status_code == 503 and "ollama serve" in response.json()["error"]


def test_talk_without_a_recognizer_says_so():
    response = say(None)
    assert response.status_code == 503 and "recognition" in response.json()["error"]


def test_a_finished_turn_is_handed_over_once():
    sessions = Sessions(detector())
    session = sessions.get(sessions.start())
    session.feed(audio(2) + np.zeros(SR, "<f4").tobytes())          # two seconds of speech, then quiet
    assert len(session.unanswered()) == 2 * SR
    assert session.unanswered() is None
