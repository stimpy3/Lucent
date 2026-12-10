"""The backend API (api/app.py), with a stand-in model."""
import io

import numpy as np
import pytest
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
                                            "encoder": "stand-in", "gru": False, "tagger": False}


def test_two_calls_do_not_share_a_latch(client):
    a, b = start(client), start(client)
    send(client, a, audio(2))
    client.post(f"/calls/{a}/asked")
    quiet = np.zeros(9 * SR, "<f4").tobytes()
    assert send(client, a, quiet).json()["records"][-1]["latched"]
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
