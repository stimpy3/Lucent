"""The backend API (api/app.py), with a stand-in model."""
import base64
import time
from unittest.mock import MagicMock

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.sessions import Sessions
from lucent import llm, tickets
from lucent.dialog import LINES
from lucent.model import SR, Detector
from lucent.profiles import BORROWERS
from lucent.store import Store


@pytest.fixture(autouse=True)
def sorting(monkeypatch):
    """A stand-in for the model that sorts words into ticket types."""
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", "on Friday") if "pay on Friday" in said
                        else ("none", ""))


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


def hear(client, call, det, distressed_s):
    """Calm speech, `distressed_s` distressed seconds, calm again long enough to leave the latch's window, a pause."""
    calm = det.infer
    send(client, call, audio(3))
    if distressed_s:
        det.infer = lambda window, n_new, hidden: (np.array((0.05, 0.05, 0.9)), None, None)
        send(client, call, audio(distressed_s))
        det.infer = calm
    send(client, call, audio(6) + np.zeros(SR, "<f4").tobytes())


def start(client, **params):
    return client.post("/calls", params=params).json()["id"]


def send(client, call, body):
    return client.post(f"/calls/{call}/audio", content=body)


def test_health(client):
    assert client.get("/health").json() == {"engine": "stand-in", "encoder": "stand-in", "device": "cpu", "m": 1.0,
                                            "gru": False, "tagger": False, "recognizer": None}


def test_a_new_call_names_the_borrower(client):
    info = client.post("/calls").json()
    assert (info["borrower"], info["overdue"]) == (llm.BORROWER, llm.OVERDUE)


def test_the_borrowers_are_listed_without_the_database(client):
    listed = client.get("/borrowers").json()
    assert [b["borrower_id"] for b in listed] == ["priya", "rahul", "suresh"]
    assert listed[2]["traits"] == ["senior", "vulnerable"] and "notes" not in listed[2]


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


def test_a_server_error_does_not_send_its_details_to_the_browser():
    det = detector()
    det.infer = MagicMock(side_effect=RuntimeError("/secret/path/model.pt is broken"))
    c = TestClient(create_app(det), raise_server_exceptions=False)
    response = send(c, start(c), audio())
    assert response.status_code == 500 and "secret" not in response.json()["error"]


def test_the_matrix_screen_gets_its_rows_and_can_run_them(client):
    assert len(client.get("/matrix").json()["tones"]) == 11
    seconds = client.post("/matrix/run", json={"inputs": ["angry", "distressed", "distressed", "distressed"]}).json()["seconds"]
    assert [s["latched"] for s in seconds] == [False, False, False, True]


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


# ---- the live call ----

def live(monkeypatch, recognizer, reply=lambda history, tone=None, borrower=None: "I see."):
    """Two seconds of calm speech, then quiet to end the turn -> (client, call id, records)."""
    monkeypatch.setattr(llm, "reply", reply)
    c = TestClient(create_app(detector(), recognizer=recognizer))
    call = start(c, pushy=True)
    return c, call, send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes()).json()["records"]


def test_a_reply_uses_the_words_and_the_tone(monkeypatch):
    asked = []
    c, call, _ = live(monkeypatch, Hears("On Friday"), lambda history, tone=None, borrower=None: asked.append((list(history), tone)) or "Good.")
    answer = c.post(f"/calls/{call}/reply").json()
    assert (answer["text"], answer["line"], answer["tone"]["id"]) == ("On Friday", "Good.", "calm")
    assert asked == [([{"role": "user", "content": "On Friday"}], "warm, normal")]
    assert c.post(f"/calls/{call}/reply").json()["line"] is None          # the same turn is answered once


def test_words_never_reach_the_decision(monkeypatch):
    runs = []
    for ears in (None, Hears("I am in terrible distress, let me talk to a manager"), Hears("I can pay"), Hears("I will pay on Friday"),
                 Hears("Yes")):
        c, call, records = live(monkeypatch, ears)
        c.post(f"/calls/{call}/reply")
        records += send(c, call, audio(6)).json()["records"]
        runs.append([{k: v for k, v in r.items() if k not in ("ms", "trace")} for r in records])
    assert all(run == runs[0] for run in runs) and runs[0][-1]["action"] == "push for payment today"


def never(history, tone=None):
    raise AssertionError("the model was asked on a locked call")


def test_after_the_button_the_model_is_never_asked_again(monkeypatch):
    c, call, _ = live(monkeypatch, Hears("hello"), never)
    assert c.post(f"/calls/{call}/handoff", json={}).json()["latched"]
    for _ in range(3):
        records = send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes()).json()["records"]
        assert all(r["latched"] and r["tone"] is None for r in records)
        assert c.post(f"/calls/{call}/reply").json()["line"] is None


def test_a_distressed_voice_hands_off_on_its_third_second():
    c = TestClient(create_app(detector((0.05, 0.05, 0.9)), recognizer=Hears("I am fine, I will pay today")))
    call = start(c, pushy=True)
    records = send(c, call, audio(4)).json()["records"]
    assert [r["latched"] for r in records] == [False, False, True, True]
    answer = c.post(f"/calls/{call}/reply").json()
    assert answer["line"] is None and answer["text"] == "" and answer["latched"]


def test_after_a_lock_the_model_is_never_asked_again(monkeypatch):
    c, call, _ = live(monkeypatch, Hears("hello"), never)
    assert send(c, call, audio(10, amplitude=1.0)).json()["records"][-1]["latched"]      # clipped throughout
    assert c.post(f"/calls/{call}/reply").json()["line"] is None


def test_a_line_being_written_when_the_call_locks_is_thrown_away(monkeypatch):
    def lock_meanwhile(history, tone=None, borrower=None):
        c.post(f"/calls/{call}/handoff", json={})
        return "So when can you pay?"
    c, call, _ = live(monkeypatch, Hears("hello"), lock_meanwhile)
    answer = c.post(f"/calls/{call}/reply").json()
    assert answer["line"] is None and answer["latched"]


@pytest.mark.parametrize("written", ["Pay today or we will go to court.", "Please send it immediately."])
def test_an_unsafe_sentence_from_the_reply_model_is_not_spoken(monkeypatch, written):
    c, call, _ = live(monkeypatch, Hears("hello"), lambda history, tone=None, borrower=None: written)
    assert c.post(f"/calls/{call}/reply").json()["line"] == LINES["empathise_en"]["text"]


def test_silence_after_a_question_gets_a_check_in(monkeypatch):
    c, call, _ = live(monkeypatch, Hears("hello"))
    c.post(f"/calls/{call}/reply")
    c.post(f"/calls/{call}/asked")
    send(c, call, np.zeros(8 * SR, "<f4").tobytes())
    answer = c.post(f"/calls/{call}/reply").json()
    assert answer["line"] == llm.CHECK_IN and not answer["latched"]


# ---- saving ----

class Notebook(Store):
    """The real store, writing its SQL into a list."""

    def __init__(self):
        self.written, self.made = [], 0

    def ticket(self, *values):
        self.made += 1

    def agreed_ticket(self, borrower):
        return None

    def _write(self, sql, values):
        self.written.append((sql.split()[0:3], values))


def test_only_a_live_call_is_saved(monkeypatch):
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "I see.")
    book = Notebook()
    c = TestClient(create_app(detector(), recognizer=Hears("hello"), store=book))
    for save in (False, True):
        call = start(c, save=save)
        send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes())
        c.post(f"/calls/{call}/reply")
        c.post(f"/calls/{call}/handoff", json={"reason": "asked for a person"})
        c.post(f"/calls/{call}/stop")
        assert bool(book.written) == save and book.made == save
    said = [v[2:] for (_, _, table), v in book.written if table == "transcript_line"]
    assert said == [("ai", llm.GREETING), ("cust", "hello"), ("ai", "I see."),
                    ("sys", "Locked to a person: asked for a person"), ("ai", llm.HANDOFF)]
    assert sum(table == "call_second" for (_, _, table), _ in book.written) == 3


def test_a_stopped_database_does_not_break_a_call(monkeypatch):
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "I see.")
    store = Store("postgresql://lucent:lucent@127.0.0.1:1/lucent")
    c = TestClient(create_app(detector(), recognizer=Hears("hello"), store=store))
    call = start(c, save=True)
    assert len(send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes()).json()["records"]) == 3
    assert c.post(f"/calls/{call}/reply").json()["line"] == "I see."
    stopped = c.post(f"/calls/{call}/stop")
    assert stopped.status_code == 200 and stopped.json()["ticket"] is None
    assert c.get("/calls/latest").json() is None


# ---- every way a call can end leaves one ticket ----

DISTRESSED = (0.05, 0.05, 0.9)


def saved_call(store, p=(0.9, 0.05, 0.05), text="I will see"):
    c = TestClient(create_app(detector(p), recognizer=Hears(text), store=store))
    return c, start(c, save=True)


def the_ticket(c):
    [ticket] = c.get("/tickets").json()
    return ticket


def test_ending_a_call_leaves_a_no_outcome_ticket(store, monkeypatch):
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "I see.")
    c, call = saved_call(store)
    send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes())
    c.post(f"/calls/{call}/reply")
    ticket = c.post(f"/calls/{call}/stop").json()["ticket"]         # a closed tab sends the same request
    assert (ticket["type"], ticket["status"], ticket["words"], ticket["new"]) == ("no_outcome", "open", "I will see", True)
    assert the_ticket(c)["number"] == ticket["number"]
    assert c.get("/calls/latest").json()["ticket"] == ticket


def test_the_button_leaves_one_handed_off_ticket_with_the_reason(store):
    c, call = saved_call(store)
    ticket = c.post(f"/calls/{call}/handoff", json={"reason": "asked for a person"}).json()["ticket"]
    assert c.post(f"/calls/{call}/stop").json()["ticket"] == ticket and ticket["status"] == "needs person"
    assert [(e["what"], e["reason"]) for e in the_ticket(c)["events"]] == [("made", "asked for a person")]


def test_a_locked_call_whose_screen_went_away_is_still_handed_off(store):
    c, call = saved_call(store, DISTRESSED)
    send(c, call, audio(3))
    ticket = c.post(f"/calls/{call}/stop").json()["ticket"]
    assert (ticket["type"], ticket["state"]) == ("handed_off", "distressed")
    assert the_ticket(c)["events"][0]["reason"] == "distress or unsure in 3 of the last 5 windows"
    assert c.get("/calls/latest").json()["status"] == "human"


def test_no_answer_to_two_check_ins_ends_the_call(store):
    c, call = saved_call(store)
    answers = []
    for _ in range(3):
        c.post(f"/calls/{call}/asked")
        send(c, call, np.zeros(8 * SR, "<f4").tobytes())
        answers.append(c.post(f"/calls/{call}/reply").json())
    assert [a["line"] for a in answers] == [llm.CHECK_IN, llm.CHECK_IN_AGAIN, llm.NO_ANSWER]
    assert [a["ended"] for a in answers] == [False, False, True]
    assert c.post(f"/calls/{call}/stop").json()["ticket"]["type"] == "no_outcome" and the_ticket(c)


def test_the_next_call_updates_the_ticket(store):
    numbers = []
    for new in (True, False):
        c, call = saved_call(store)
        ticket = c.post(f"/calls/{call}/stop").json()["ticket"]
        numbers.append(ticket["number"])
        assert ticket["new"] is new
    assert numbers[0] == numbers[1] and len(the_ticket(c)["events"]) == 2


# ---- Ava closes the call ----

class Says:
    """Hears the next of these each time."""

    def __init__(self, *texts):
        self.texts = list(texts)

    def text(self, clip):
        return self.texts.pop(0)


def said(c, call, seconds=2):
    """The borrower says the next thing -> the records, and Ava's answer."""
    records = send(c, call, audio(seconds) + np.zeros(SR, "<f4").tobytes()).json()["records"]
    return records, c.post(f"/calls/{call}/reply").json()


def agreeing(store, *texts, p=(0.9, 0.05, 0.05)):
    c = TestClient(create_app(detector(p), recognizer=Says(*texts), store=store))
    return c, start(c, save=True)


def test_a_promise_and_a_yes_close_the_call_with_the_ticket(store):
    c, call = agreeing(store, "I will pay on Friday", "Yes")
    _, first = said(c, call)
    records, last = said(c, call)
    assert "Shall I note that?" in first["line"] and not first["ended"]
    assert last["line"] == "Thank you. Your ticket number is 101. Goodbye." and last["ended"]
    assert not any(r["latched"] for r in records)
    ended = c.post(f"/calls/{call}/stop").json()["ticket"]
    assert (ended["type"], ended["status"], ended["words"]) == ("promise", "open", "I will pay on Friday")
    assert the_ticket(c)["number"] == ended["number"] and c.get("/calls/latest").json()["status"] == "ended"
    assert "You have an open ticket, number 101" in c.post("/calls?save=1").json()["greeting"]


def test_a_no_saves_nothing(store):
    c, call = agreeing(store, "I will pay on Friday", "No")
    said(c, call)
    _, answer = said(c, call)
    assert answer["line"] == tickets.NOT_NOTED and not answer["ended"] and c.get("/tickets").json() == []


def test_a_lock_during_the_read_back_wins(store):
    c, call = agreeing(store, "I will pay on Friday", "Yes")
    said(c, call)
    send(c, call, audio(10, amplitude=1.0))         # clipped throughout: the latch closes
    answer = c.post(f"/calls/{call}/reply").json()
    assert answer["latched"] and answer["line"] is None and not answer["ended"]
    c.post(f"/calls/{call}/stop")
    assert the_ticket(c)["type"] == "handed_off"


@pytest.mark.parametrize("p, offered", [((0.9, 0.05, 0.05), True), ((0.05, 0.9, 0.05), False)])
def test_the_latest_date_is_offered_to_a_calm_voice_only(monkeypatch, p, offered):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", "next month"))
    c = TestClient(create_app(detector(p), recognizer=Says("I can pay next month"), store=None))
    _, answer = said(c, start(c), seconds=3)
    assert answer["line"].startswith("The latest date I can offer is" if offered else "You are asking for more time")
    assert not answer["latched"]


def test_a_handoff_gets_its_own_ticket_even_just_after_a_yes(store):
    c, call = agreeing(store, "I will pay on Friday", "Yes")
    said(c, call), said(c, call)
    assert c.post(f"/calls/{call}/handoff", json={}).json()["ticket"]["type"] == "handed_off"
    assert {t["type"] for t in c.get("/tickets").json()} == {"promise", "handed_off"}


# ---- the borrowers ----

@pytest.mark.parametrize("who", BORROWERS, ids=lambda b: b.borrower_id)
def test_each_borrower_gets_their_own_call(client, who):
    info = client.post("/calls", params={"borrower": who.borrower_id}).json()
    assert (info["borrower"], info["overdue"], info["greeting"]) == (who.name, who.overdue, who.greeting)
    prompt = llm.prompt_for(who)
    assert f"{who.overdue} rupees" in prompt and who.loan_type in prompt
    assert not any(c["summary"] in prompt for c in who.history)        # nothing for the model to repeat


def test_an_unknown_borrower_is_an_error(client):
    r = client.post("/calls", params={"borrower": "nobody"})
    assert (r.status_code, r.json()["error"]) == (404, "no such borrower: nobody")


def test_a_vulnerable_borrower_is_never_pushed(client):
    records = send(client, start(client, borrower="suresh", pushy=True), audio(6)).json()["records"]
    assert not any(r["action"] == "push for payment today" for r in records)
    records = send(client, start(client, borrower="priya", pushy=True), audio(6)).json()["records"]
    assert any(r["action"] == "push for payment today" for r in records)


def test_a_vulnerable_borrower_is_not_asked_for_a_day(monkeypatch):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", ""))
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "Smaller instalments could help.")
    lines = {}
    for who in ("rahul", "suresh"):
        c = TestClient(create_app(detector(), recognizer=Hears("Yes, go ahead.")))
        call = start(c, borrower=who)
        send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes())
        lines[who] = c.post(f"/calls/{call}/reply").json()["line"]
    assert lines == {"rahul": tickets.WHICH_DAY, "suresh": "Smaller instalments could help."}


def test_a_ticket_and_the_last_call_belong_to_the_borrower(store):
    c = TestClient(create_app(detector(), store=store))
    first = c.post("/calls?save=1&borrower=rahul").json()
    ticket = c.post(f"/calls/{first['id']}/stop").json()["ticket"]
    assert (ticket["borrower_name"], ticket["amount"]) == ("Rahul Verma", 16800)
    c.post(f"/calls/{c.post('/calls?save=1&borrower=priya').json()['id']}/stop")
    time.sleep(0.5)             # writes wait in a queue
    assert c.get("/calls/latest?borrower=rahul").json()["ticket"]["number"] == ticket["number"]
    assert c.get("/calls/latest?borrower=suresh").json() is None


@pytest.mark.parametrize("who", BORROWERS, ids=lambda b: b.borrower_id)
def test_words_never_reach_the_decision_for_a_borrower(monkeypatch, who):
    monkeypatch.setattr(llm, "reply", lambda history, tone=None, borrower=None: "I see.")
    runs = []
    for ears in (None, Hears("I am in terrible distress, let me talk to a manager"), Hears("Yes")):
        c = TestClient(create_app(detector(), recognizer=ears))
        call = start(c, borrower=who.borrower_id, pushy=True)
        records = send(c, call, audio(2) + np.zeros(SR, "<f4").tobytes()).json()["records"]
        c.post(f"/calls/{call}/reply")
        records += send(c, call, audio(6)).json()["records"]
        runs.append([{k: v for k, v in r.items() if k not in ("ms", "trace")} for r in records])
    assert all(run == runs[0] for run in runs)


def test_a_senior_borrower_hears_a_slower_greeting(client):
    speeds = {b.borrower_id: client.post("/calls", params={"borrower": b.borrower_id}).json()["speed"] for b in BORROWERS}
    assert speeds == {"priya": 1.0, "rahul": 1.0, "suresh": 0.85}
    listed = client.get("/borrowers").json()
    assert "Latest pay date: 5 days." in listed[1]["changes"] and len(listed[2]["changes"]) == 2


def test_an_hni_who_stays_tense_gets_a_person_and_the_reason_is_kept(store):
    angry, why = detector((0.05, 0.9, 0.05)), "needs help: tense for 8 seconds (priority customer)"
    c = TestClient(create_app(angry, recognizer=Hears("hello"), store=store))
    call = c.post("/calls?save=1&borrower=priya").json()["id"]
    records = send(c, call, audio(9)).json()["records"]
    assert [r["latched"] for r in records] == [False] * 7 + [True] * 2
    assert records[7]["reason"] == records[8]["reason"] == why
    assert c.post(f"/calls/{call}/reply").json()["reason"] == why
    c.post(f"/calls/{call}/stop")          # the screen went away before saying so
    time.sleep(0.5)             # writes wait in a queue
    assert c.get("/calls/latest?borrower=priya").json()["latch_reason"] == why


def test_the_matrix_screen_takes_a_borrower(client):
    body = {"inputs": ["angry"] * 8, "borrower": "priya"}
    assert client.post("/matrix/run", json=body).json()["seconds"][-1]["latched"]
    assert client.post("/matrix/run", json={**body, "borrower": "nobody"}).status_code == 404


@pytest.mark.parametrize("who", BORROWERS, ids=lambda b: b.borrower_id)
def test_a_made_up_profile_with_their_facts_runs_as_they_do(client, who):
    facts = {k: getattr(who, k) for k in ("age", "broken_promises", "segment", "vulnerable")}
    inputs = ["calm"] * 5 + ["angry"] * 5
    made = client.post("/matrix/run", json={"inputs": inputs, "profile": facts}).json()
    assert made == client.post("/matrix/run", json={"inputs": inputs, "borrower": who.borrower_id}).json()


def test_a_plain_made_up_profile_is_no_profile_and_bad_ones_are_refused(client):
    plain = {"age": 35, "broken_promises": 0, "segment": "retail", "vulnerable": False}
    run = lambda **body: client.post("/matrix/run", json={"inputs": ["calm"] * 5, **body})
    assert run(profile=plain).json() == run().json()
    for bad in ({**plain, "age": 17}, {**plain, "broken_promises": 11}, {**plain, "segment": "gold"}, {"age": 40}):
        assert run(profile=bad).status_code == 422
    assert run(profile=plain, borrower="priya").status_code == 422


def test_cli_cpu_flag_forces_cpu_device(monkeypatch):
    import sys
    import uvicorn
    from api import __main__ as cli

    seen = {}
    det = detector()
    monkeypatch.setattr(cli, "make_detector", lambda engine, device=None: seen.update(det=(engine, device)) or det)
    monkeypatch.setattr(cli, "make_tagger", lambda device=None: seen.update(tagger=device) or None)
    monkeypatch.setattr(cli, "make_recognizer", lambda size, device=None: seen.update(asr=(size, device)) or None)
    monkeypatch.setattr(cli, "load_key", lambda *a, **kw: None)
    monkeypatch.setattr(cli.llm, "warm", lambda: None)
    monkeypatch.setattr(cli, "Store", lambda: type("S", (), {"ready": lambda self: False,
                                                             "seed_borrowers": lambda self: None,
                                                             "sample_tickets": lambda self: None})())
    monkeypatch.setattr(uvicorn, "run", lambda *a, **kw: None)

    monkeypatch.setattr(sys, "argv", ["api", "--engine", "e2v-base", "--cpu"])
    cli.main()
    assert seen == {"det": ("e2v-base", "cpu"), "tagger": "cpu", "asr": ("base", "cpu")}

    seen.clear()
    monkeypatch.setattr(sys, "argv", ["api"])
    cli.main()
    assert seen == {"det": ("e2v-gru", None), "tagger": None, "asr": ("base", None)}


@pytest.fixture(autouse=True)
def old_settings(monkeypatch):
    """These tests count seconds from the start of a call and use the HNI rules, both changed 14 Dec."""
    monkeypatch.setattr("api.sessions.WARMUP_S", 0)
    monkeypatch.setattr("lucent.profiles.HNI_ON", True)


def test_the_hni_rules_are_off_by_default(monkeypatch):
    monkeypatch.undo()
    from lucent import matrix, profiles
    assert "hni" not in profiles.traits(profiles.BORROWERS[0])
    assert matrix.run(["angry"] * 6, profiles.BORROWERS[0])[-1]["latched"] is False


def test_a_screen_can_follow_a_phone_call_and_still_read_it_after_it_ends(client):
    assert client.get("/calls/phone").json() is None
    call = start(client, phone=1)
    now = client.get("/calls/phone").json()
    assert now["id"] == call and now["live"] is True
    first = client.get(f"/calls/{call}/follow").json()
    assert first["lines"][0]["speaker"] == "ai" and first["records"] == [] and first["ended"] is False
    send(client, call, audio(2))
    seen = client.get(f"/calls/{call}/follow").json()
    assert len(seen["records"]) == 2
    assert client.get(f"/calls/{call}/follow?records=2&lines=1").json()["records"] == []     # only what is new
    client.post(f"/calls/{call}/stop")
    over = client.get(f"/calls/{call}/follow").json()
    assert over["ended"] is True and over["lines"][-1]["text"] == "Call ended"
    assert client.get("/calls/phone").json()["live"] is False


def test_a_call_from_the_browser_is_not_offered_as_a_phone_call(client):
    start(client)
    assert client.get("/calls/phone").json() is None


def test_following_a_call_that_is_gone_says_so(client):
    assert client.get("/calls/nope/follow").status_code == 404


@pytest.mark.parametrize("distressed_s, offered", [(0, True), (1, False)])
def test_no_latest_date_once_distress_has_been_heard(monkeypatch, distressed_s, offered):
    monkeypatch.setattr(tickets, "sort", lambda said, asked="": ("promise", "next month"))
    det = detector()
    c = TestClient(create_app(det, recognizer=Says("I can pay next month"), store=None))
    call = start(c)
    hear(c, call, det, distressed_s)
    answer = c.post(f"/calls/{call}/reply").json()
    assert answer["line"].startswith("The latest date I can offer is") == offered and not answer["latched"]


# ---- talking over (docs/SPEC-barge-in.md) ----

QUIET = np.zeros(2 * SR, "<f4").tobytes()


def cut_in(client, call, seconds=2):
    """The screen cut the agent off, then the borrower spoke for `seconds`, then paused."""
    client.post(f"/calls/{call}/interrupted")
    return send(client, call, audio(seconds) + QUIET).json()["records"]


def test_two_talk_overs_close_pressure(client):
    call = start(client, pushy=True)
    assert "push for payment today" in send(client, call, audio(8) + QUIET).json()["records"][-3]["allowed"]
    first = cut_in(client, call)
    assert [r["talk_over"] for r in first if "talk_over" in r] == [1] and not any(r.get("easing") for r in first)
    second = cut_in(client, call)
    assert [r["talk_over"] for r in second if "talk_over" in r] == [2]
    spoken = [r for r in second if r["speech"]]
    assert spoken[-1]["easing"] and spoken[-1]["tone"]["id"] == "let_finish" and not spoken[-1]["latched"]
    assert "push for payment today" not in spoken[-1]["allowed"]


def test_a_cut_with_under_a_second_of_speech_does_not_count(client):
    call = start(client)
    send(client, call, audio(3) + QUIET)
    records = cut_in(client, call, seconds=1) + send(client, call, audio(3)).json()["records"]      # 0.7 s of speech
    assert not any("talk_over" in r or "easing" in r for r in records)


def test_a_counted_talk_over_is_written_into_the_call(monkeypatch):
    c, call, _ = live(monkeypatch, Hears("hello"))
    cut_in(c, call)
    lines = c.get(f"/calls/{call}/follow").json()["lines"]
    assert [line["text"] for line in lines if line["speaker"] == "sys"] == ["Talked over Ava"]


def test_an_interruption_on_an_unknown_call_is_an_error(client):
    assert client.post("/calls/nope/interrupted").status_code == 404
