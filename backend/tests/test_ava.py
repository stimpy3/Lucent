"""The Sarvam Ava (api/ava.py) through the API, with a stand-in voice: nothing is sent anywhere."""
import base64
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.ava import TEXT, Ava
from lucent import agent
from lucent.dialog import LINES
from lucent.model import SR
from lucent.sarvam import Sarvam
from test_api import audio, detector, hear

FRIDAY = date.today() + timedelta(days=3)


class Voice:
    """Hears the scripted lines in turn. As the reply reader it gives the label scripted for each."""
    name = "Sarvam"

    def __init__(self, *turns):
        self.turns, self.label = list(turns), None

    def text(self, clip, lang):
        said, self.label = self.turns.pop(0)
        return said

    def chat(self, messages):
        system = messages[0]["content"]
        if "Classify" in system:
            return self.label
        return FRIDAY.isoformat() if "YYYY-MM-DD" in system else "ठीक है, बताइए।"

    def speech(self, text, lang="hi", keep=False):
        return b"wav"


def store():
    db = MagicMock()
    db.borrowers.return_value = db.agreed_ticket.return_value = None
    db.ticket.return_value = {"number": 101, "type": "promise"}
    return db


def call(voice, db=None, **params):
    client = TestClient(create_app(detector(), store=db, ava=Ava(voice)))
    info = client.post("/calls", params={"save": 1, **params}).json()
    return client, info


def turn(client, info):
    client.post(f"/calls/{info['id']}/audio", content=audio(3) + np.zeros(SR, "<f4").tobytes())
    return client.post(f"/calls/{info['id']}/reply").json()


def test_the_call_opens_in_hindi_with_the_consent_line_and_audio():
    _, info = call(Voice())
    assert "स्टॉप" in info["greeting"] and base64.b64decode(info["audio"]) == b"wav"
    assert info["handoff_audio"] and info["voice"] == "Sarvam"


def test_a_date_is_read_back_then_noted_as_a_scored_promise():
    db = store()
    client, info = call(Voice(("on Friday", "date"), ("yes", "yes")), db, lang="en")
    first = turn(client, info)
    assert first["line"].startswith("So you will pay") and not first["ended"]
    last = turn(client, info)
    assert last["ended"] and "ticket number is 101" in last["line"]
    kind, report = db.ticket.call_args.args[3], db.ticket.call_args.args[-1]
    assert kind == "promise" and report["credibility"]["reasons"] and report["heard"]


def test_asking_to_stop_hands_the_call_to_a_person():
    client, info = call(Voice(("stop", "person")))
    answer = turn(client, info)
    assert answer["latched"] and answer["line"] is None and "stop" in answer["reason"]


def test_a_vulnerable_borrower_is_not_asked_for_money_or_a_date():
    client, info = call(Voice(("yes", "yes")), borrower="suresh", lang="en")
    assert "rupees" not in info["greeting"] and "pay" not in info["greeting"]
    assert turn(client, info)["line"] == "ठीक है, बताइए।"        # the model's words for "empathise" only


def test_the_talk_screen_gets_the_route_the_evasive_flag_and_the_report():
    voice = Voice(*[("the weather is nice", "off_topic")] * 3, ("on Friday", "date"), ("yes", "yes"))
    client, info = call(voice, store(), lang="en")
    for _ in range(3):
        answer = turn(client, info)
    assert answer["flow"]["read_as"] == "off_topic" and len(answer["evading"]["why"]) == 3
    assert answer["report"] is None
    answer = turn(client, info)          # three dodges brought the last question: one date ends it
    report = answer["report"]
    assert report["outcome"] == "agreed to pay" and report["agreed_date"] == FRIDAY.isoformat()
    assert report["ticket"] == 101 and report["voice_states"] and report["credibility"]


def test_a_handoff_report_says_why():
    client, info = call(Voice(("stop", "person")), store(), lang="en")
    turn(client, info)
    done = client.post(f"/calls/{info['id']}/handoff", json={"reason": "safety latch"}).json()
    assert "asked to stop" in done["report"]["outcome"] and done["report"]["credibility"] is None
    assert client.post(f"/calls/{info['id']}/mode", json={"pressure": True}).status_code == 200


@pytest.mark.parametrize("distressed_s, line", [(0, "lastdate"), (1, "empathise")])
def test_no_deadline_once_distress_has_been_heard(distressed_s, line):
    """Calm again after a distressed second: asking for more time gets no latest date."""
    det = detector()
    client = TestClient(create_app(det, store=None, ava=Ava(Voice(("give me more time", "later")))))
    info = client.post("/calls", params={"lang": "en"}).json()
    hear(client, info["id"], det, distressed_s)
    answer = client.post(f"/calls/{info['id']}/reply").json()
    assert answer["flow"]["line"] == line and not answer["latched"]


def upset_from_the_start(voice, seconds=2):
    """A call whose only speech so far reads distressed: all of it inside the warm-up."""
    det = detector((0.05, 0.05, 0.9))
    client = TestClient(create_app(det, store=None, ava=Ava(voice)))
    info = client.post("/calls", params={"lang": "en"}).json()
    client.post(f"/calls/{info['id']}/audio", content=audio(seconds) + np.zeros(SR, "<f4").tobytes())
    return client.post(f"/calls/{info['id']}/reply").json()


@pytest.mark.parametrize("said", [("give me more time", "later"), ("on Friday", "date")])
def test_words_are_not_read_as_a_calm_voice_while_warming_up(said):
    answer = upset_from_the_start(Voice(said))
    assert answer["flow"]["line"] == "empathise" and not answer["latched"]


CLIPPED = audio(1, amplitude=1.0)       # poor audio: the latch allows no pressure after it


def calm_call_with_pressure(voice):
    client = TestClient(create_app(detector(), store=None, ava=Ava(voice)))
    info = client.post("/calls", params={"lang": "en"}).json()
    client.post(f"/calls/{info['id']}/mode", json={"pressure": True})
    client.post(f"/calls/{info['id']}/audio", content=audio(8) + np.zeros(SR, "<f4").tobytes())
    return client, info


def test_no_push_after_the_latch_has_withdrawn_it():
    client, info = calm_call_with_pressure(Voice(("let me think", "off_topic")))
    client.post(f"/calls/{info['id']}/audio", content=CLIPPED)
    assert client.post(f"/calls/{info['id']}/reply").json()["flow"]["line"] != "push"


def test_a_push_being_worded_is_dropped_if_the_latch_withdraws_it():
    class Meanwhile(Voice):
        def chat(self, messages):
            if "Classify" not in messages[0]["content"]:
                client.post(f"/calls/{info['id']}/audio", content=CLIPPED)
                return "Can you pay today?"
            return self.label

    client, info = calm_call_with_pressure(Meanwhile(("let me think", "off_topic")))
    answer = client.post(f"/calls/{info['id']}/reply").json()
    assert answer["line"] == LINES["empathise_en"]["text"]


@pytest.mark.parametrize("written, fine", [("आप कब तक जमा कर पाएँगी?", False), ("क्या आप आज दे सकती हैं?", False),
                                           ("मैं आपकी मदद कर सकती हूँ। कब तक हो पाएगा?", True)])
def test_a_reply_that_takes_the_borrower_for_a_woman_is_not_spoken(written, fine):
    assert agent.safe(written, "ask_date") == fine


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_the_second_check_in_is_worded_differently(lang):
    client, info = call(Voice(), lang=lang)
    lines = []
    for _ in range(3):
        client.post(f"/calls/{info['id']}/asked")
        client.post(f"/calls/{info['id']}/audio", content=np.zeros(8 * SR, "<f4").tobytes())
        lines.append(client.post(f"/calls/{info['id']}/reply").json()["line"])
    assert lines == [TEXT[f"{name}_{lang}"] for name in ("checkin", "checkin_again", "noanswer")]
    assert lines[0] != lines[1]


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_if_sarvam_cannot_be_reached_whisper_hears_in_the_calls_language(lang):
    heard = []

    class Offline(Sarvam):
        def _post(self, *args):
            raise OSError("no network")

    def text(audio, lang="en"):
        heard.append(lang)
        return "words"
    assert Offline("key", fallback=SimpleNamespace(text=text)).text(np.zeros(SR, np.float32), lang) == "words"
    assert heard == [lang]
