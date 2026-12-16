"""The Lucent backend API. Routes only pass requests on; every action a call returns has already been
through the safety latch (lucent/latch.py). Only live calls and tickets are saved, never audio. Errors look like {"error": "..."}.
"""
import asyncio
import base64
import logging
import threading
import time
from dataclasses import asdict
from datetime import datetime
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from api import ava as sarvam_ava
from api.sessions import Sessions, notice_first, samples
from lucent import agent, llm, matrix, profiles
from lucent.dialog import LINES
from lucent.sarvam import load_key
from lucent.tickets import TYPES, close_by, goodbye, greeting, needs_person

log = logging.getLogger("lucent")
PHONE_GONE_S = 5                # the phone program asks every second: silent this long = not running

CHECK_INS = 2                   # unanswered, before the agent says goodbye
CARRY_ON = ("continue", matrix.PUSH.value)        # the actions on which a latest date may be offered
closing_moves = ("confirm", "bye", "callback", "noanswer")     # Sarvam Ava's lines that end a call


def checked(line, tone, allowed):
    """The reply model's own sentence, or the empathise line if it holds a threat, or urgency while pressure is
    closed (agent.safe)."""
    pressing = tone.action == matrix.PUSH.value and matrix.PUSH.value in allowed
    return line if agent.safe(line, "push" if pressing else "empathise") else LINES["empathise_en"]["text"]


def withdrawn(move, s):
    """True if the latch no longer allows the line that was chosen: a push, or a latest date."""
    if move == "push":
        return matrix.PUSH.value not in s.allowed
    if move == "warn":
        return "warn about consequences" not in s.allowed or s.call.guard.no_pressure
    return move in ("lastdate", "final") and s.call.guard.no_pressure


class Line(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Said(BaseModel):
    audio: str                  # base64 of 16 kHz float32
    history: list[Line] = []


class Custom(BaseModel):
    """A made-up profile for the Matrix screen: the facts the matrix reads, never saved."""
    age: int = Field(ge=18, le=100)
    broken_promises: int = Field(ge=0, le=10)
    segment: Literal["retail", "hni"]
    vulnerable: bool


class Seconds(BaseModel):
    inputs: list[Literal[tuple([*matrix.INPUTS, *matrix.SKIPPED])]]
    borrower: str | None = None     # whose profile; neither = no profile
    profile: Custom | None = None   # or a made-up one


class Mode(BaseModel):
    pressure: bool


class Ring(BaseModel):
    borrower: str | None = None
    lang: Literal["hi", "en"] = "en"


class Waiting(BaseModel):
    """What the phone program (phone/__main__.py) says each time it asks for work."""
    logged_in: bool         # the softphone has registered with it
    busy: bool              # it is ringing or in a call


class Handoff(BaseModel):
    reason: str = "asked for a person"


def create_app(det, tagger=None, recognizer=None, store=None, ava=None):
    """ava: api/ava.py's Hindi and English Ava, or None for the offline one."""
    app = FastAPI(title="Lucent")
    sessions = Sessions(det, tagger)
    asr_lock = threading.Lock()         # its own lock: recognition never delays the per-second updates

    def note(call_id, s, speaker, text):
        s.log.append({"at_s": s.clock(), "speaker": speaker, "text": text})        # for a screen following the call
        if s.saved:
            store.line(call_id, s.clock(), speaker, text)

    def error(status, message):
        return JSONResponse({"error": message}, status_code=status)

    app.add_exception_handler(StarletteHTTPException, lambda request, e: error(e.status_code, e.detail))
    app.add_exception_handler(ValueError, lambda request, e: error(400, str(e)))
    app.add_exception_handler(KeyError, lambda request, e: error(404, f"no such call: {e.args[0]}"))
    app.add_exception_handler(llm.ReplyError, lambda request, e: error(503, str(e)))
    def unexpected(request, e):
        log.error("request failed", exc_info=e)     # the details stay here, not in the browser
        return error(500, f"the server hit an error ({type(e).__name__}): see the backend's terminal")

    app.add_exception_handler(Exception, unexpected)

    @app.get("/health")
    def health():
        return {"engine": det.name, "encoder": det.encoder, "device": det.dev, "m": det.m,
                "gru": hasattr(det, "gru"), "tagger": tagger is not None,
                "recognizer": ava.voice.name if ava else getattr(recognizer, "name", None),
                **({"voice": ava.voice.name} if ava else {})}

    # ---- plain conversation: no emotion, no matrix, nothing kept ----

    @app.post("/talk")
    def talk(body: Said):
        if recognizer is None:
            raise HTTPException(503, "speech recognition is not set up: run python -m lucent.asr")
        with asr_lock:
            text = recognizer.text(samples(base64.b64decode(body.audio)))
        if not text:
            return {"text": "", "reply": llm.NOT_HEARD}
        history = [line.model_dump() for line in body.history]
        return {"text": text, "reply": llm.reply([*history, {"role": "user", "content": text}])}

    # ---- the Matrix screen ----

    @app.get("/matrix")
    def matrix_rows():
        return matrix.rows(crying=sessions.cry is not None, notice_first=notice_first())

    @app.post("/matrix/run")
    def matrix_run(body: Seconds):
        if body.borrower and body.profile:
            raise HTTPException(422, "send a borrower or a profile, not both")
        who = body.profile or borrower(body.borrower)
        return {"seconds": matrix.run(body.inputs, who, notice_first()), "traits": profiles.traits(who) if who else [],
                "changes": profiles.changes(who) if who else []}

    # ---- borrowers ----

    def borrowers():
        """From the database; with it stopped, the same rows from the code."""
        return (store and store.borrowers()) or list(profiles.BORROWERS)

    @app.get("/borrowers")
    def all_borrowers():
        hidden = ("greeting", "notes")          # Ava's, not the screen's
        return [{**{k: v for k, v in asdict(b).items() if k not in hidden}, "traits": profiles.traits(b),
                 "changes": profiles.changes(b)}
                for b in borrowers()]

    def borrower(borrower_id):
        """That borrower's row, None without an id, or 404."""
        if borrower_id is None:
            return None
        found = next((b for b in borrowers() if b.borrower_id == borrower_id), None)
        if found is None:
            raise HTTPException(404, f"no such borrower: {borrower_id}")
        return found

    # ---- tickets ----

    def shown(ticket):
        """A ticket with the names the screens use."""
        t = TYPES[ticket["type"]]
        return {**ticket, "label": t.label, "next": t.next}

    def leave_ticket(call_id, s, kind, offer=None):
        """The one ticket a saved call ends in: the offer they agreed to, or the way it ended. Asking again gives
        the same one, but a handoff always gets its own. None = it was not saved."""
        if s.saved and (s.ticketed is None or kind == "handed_off" and s.ticketed != kind):
            s.ticketed = kind
            words = offer.said if offer else next(
                (line["content"] for line in reversed(s.lines) if line["role"] == "user"), "")
            state, flag = s.heard
            report = s.report(kind)
            saved = store.ticket(call_id, s.name, s.amount, kind, words, state,
                                 needs_person(kind, state, flag) or s.call.guard.notice,
                                 offer.close_by if offer else close_by(kind, words, datetime.now()),
                                 report)
            s.ticket = saved and {**shown(saved), "report": report}
        return s.ticket

    @app.get("/tickets")
    def all_tickets():
        """The soonest to close first. null = the database is stopped."""
        rows = store and store.tickets()
        return None if rows is None else [shown(t) for t in rows]

    @app.post("/tickets/{number}/close")
    def close_ticket(number: int):
        closed = store and store.close_ticket(number)
        if closed is None:
            raise HTTPException(503, "not saved: start the database with docker compose up -d")
        if not closed:
            raise HTTPException(404, f"no such ticket: {number}")
        return {}

    # ---- the Call button ringing a real phone ----

    dialler = {"seen": float("-inf"), "logged_in": False, "busy": False, "ring": None}

    @app.post("/phone/ring")
    def ring_phone(body: Ring):
        """ringing false = the screen makes its own call with the microphone: LUCENT_RING is 0 (environment or .env,
        read on every press), or no phone program is running."""
        if load_key(name="LUCENT_RING") == "0":
            return {"ringing": False}
        if time.monotonic() - dialler["seen"] > PHONE_GONE_S:
            return {"ringing": False}
        if not dialler["logged_in"]:
            raise HTTPException(409, "the phone has not logged in: open Linphone and keep it on screen")
        if dialler["busy"] or dialler["ring"]:
            raise HTTPException(409, "the phone is already ringing or in a call")
        borrower(body.borrower)                  # 404 here, not in the phone program
        dialler["ring"] = body.model_dump()
        return {"ringing": True}

    @app.post("/phone/next")
    def next_ring(body: Waiting):
        dialler.update(seen=time.monotonic(), logged_in=body.logged_in, busy=body.busy)
        ring, dialler["ring"] = dialler["ring"], None
        return {"ring": ring}

    # ---- calls: audio in, one record per second out ----

    @app.post("/calls")
    def start_call(vulnerable: bool = False, pushy: bool = False, save: bool = False, phone: bool = False,
                   borrower_id: str | None = Query(None, alias="borrower"), lang: str = "hi"):
        if lang not in sarvam_ava.LANGUAGES:
            raise ValueError(f"lang must be one of {', '.join(sarvam_ava.LANGUAGES)}")
        b = borrower(borrower_id)
        call_id = sessions.start(vulnerable, pushy, saved=save and store is not None, borrower=b, phone=phone)
        s = sessions.get(call_id)
        s.greeting = opening = b.greeting if b else llm.GREETING
        if s.saved:
            store.start(call_id, s.name, s.amount, det.name)
            s.greeting = greeting(opening, store.agreed_ticket(s.name), datetime.now())
        handoff, sound = llm.HANDOFF, {}
        if ava:
            s.talk = sarvam_ava.Talk(lang, b, s.vulnerable)
            move = "gentle" if s.vulnerable else "open"
            s.greeting = ava.fixed(s.talk, move)
            s.talk.said(move if move == "open" else "empathise", s.greeting)
            handoff = ava.fixed(s.talk, "handoff")
            sound = {"audio": ava.audio(s.greeting, lang), "handoff_audio": ava.audio(handoff, lang)}
        note(call_id, s, "ai", s.greeting)
        return {"id": call_id, "greeting": s.greeting, "handoff": handoff, **sound,
                "borrower": s.name, "overdue": s.amount,
                "speed": s.call.matrix.spoken.speed, **health()}

    @app.get("/calls/latest")
    def latest(borrower_id: str | None = Query(None, alias="borrower")):
        b = borrower(borrower_id)
        call = store and store.latest(b and b.name)
        return call and {**call, "ticket": call["ticket"] and shown(call["ticket"])}

    @app.get("/calls/phone")
    def phone_call():
        """The newest real phone call, live or just ended, for the Chats page to follow. None when there is none."""
        found = sessions.latest_phone()
        if found is None:
            return None
        call_id, s = found
        return {"id": call_id, "borrower": s.name, "borrower_id": s.borrower.borrower_id if s.borrower else None,
                "overdue": s.amount, "live": not s.ended, "seconds": s.clock()}

    @app.get("/calls/{call_id}/follow")
    def follow(call_id: str, records: int = 0, lines: int = 0):
        """What a call has produced since the screen last asked: the records and lines after the first `records`
        and `lines`, and whether it has ended. Read only."""
        s = sessions.watch(call_id)
        talk = s.talk
        return {"records": s.records[records:], "lines": s.log[lines:], "ended": s.ended, "ticket": s.ticket,
                **({"flow": talk.flow, "evading": talk.evading(), "explained": talk.answered(),
                    "report": s.screen_report() if s.ended else None} if talk else {})}

    @app.post("/calls/{call_id}/audio")
    async def call_audio(call_id: str, request: Request):
        body = await request.body()

        def work():
            with sessions.lock:
                s = sessions.get(call_id)
                records = s.feed(body)
            for r in records:
                if "talk_over" in r:
                    note(call_id, s, "sys", "Talked over Ava")
                if s.saved:
                    store.second(call_id, r)
            return {"records": records}

        return await asyncio.to_thread(work)

    @app.post("/calls/{call_id}/interrupted")
    def interrupted(call_id: str):
        """The screen or the phone cut the agent off. It counts as talking over only if speech follows."""
        with sessions.lock:
            s = sessions.get(call_id)
            s.call.interrupted(s.clock())
        return {}

    @app.post("/calls/{call_id}/asked")
    def asked(call_id: str):
        """The agent finished a question: silence from here counts."""
        with sessions.lock:
            sessions.get(call_id).call.asked()
        return {}

    @app.post("/calls/{call_id}/reply")
    def reply(call_id: str):
        """The agent's next line, in the tone the matrix chose: about a ticket if the words call for one, else from the
        reply model. A locked call gets none: the model is not asked, and a line it was already writing is thrown
        away."""
        with sessions.lock:
            talking = sessions.get(call_id).talk is not None
        if talking:
            return ava_reply(call_id)
        if recognizer is None:
            raise HTTPException(503, "speech recognition is not set up: run python -m lucent.asr")
        with sessions.lock:
            s = sessions.get(call_id)
            guard, base = s.call.guard, s.call.matrix.tone
            tone = s.call.matrix.spoken          # as said to this borrower
            clip = None if guard.latched else s.unanswered()
        text, line, ended, written = "", None, False, False
        if clip is not None:
            with asr_lock:
                text = recognizer.text(clip)
            asked = s.lines[-1]["content"] if s.lines else s.greeting
            if text:
                s.check_ins = 0
                s.lines.append({"role": "user", "content": text})
                note(call_id, s, "cust", text)
            if not text:
                line = llm.NOT_HEARD
            elif not guard.latched:
                may_ask = "do not ask for money" not in tone.tone and not s.vulnerable     # no asking for a day
                line, agreed = s.closing.hear(text, asked, may_ask, datetime.now(),
                                              may_offer_date=(tone.action in CARRY_ON and not s.vulnerable
                                                              and not guard.no_pressure))
                if agreed:
                    s.low_yes = s.low
                s.low = False
                if agreed and not guard.latched:
                    line, ended = goodbye(leave_ticket(call_id, s, agreed.kind, agreed)), True
                elif line is None and not guard.latched:
                    line, written = llm.reply(s.lines, tone.tone, s.borrower), True
        elif base is matrix.CHECK_IN:
            s.check_ins += 1
            ended = s.check_ins > CHECK_INS
            line = llm.NO_ANSWER if ended else llm.CHECK_IN
        with sessions.lock:
            if guard.latched:
                line = None
            elif written:
                line = checked(line, tone, s.allowed)
            change = None
            if line:
                s.lines.append({"role": "assistant", "content": line})
                if tone.id != s.tone:
                    s.tone, change = tone.id, f"Tone: {tone.tone}"
                    note(call_id, s, "sys", change)
                note(call_id, s, "ai", line)
            return {"text": text, "line": line, "change": change, "tone": tone and tone.short, "latched": guard.latched,
                    "ended": ended and line is not None, "reason": s.call.matrix.reason}

    def ava_reply(call_id):
        """The same, for the Hindi and English Ava (api/ava.py): her next line and its audio. The network calls
        are made outside the model's lock, and the latch is checked again before anything is said."""
        with sessions.lock:
            s = sessions.get(call_id)
            guard, talk, base = s.call.guard, s.talk, s.call.matrix.tone
            tone = s.call.matrix.spoken
            clip = None if guard.latched else s.unanswered()
        text, ended, words, how, move, day, agreed_words = "", False, None, "fixed line", None, None, False
        state, action = s.heard[0] or "calm", s.action or "continue"       # none yet: no speech has been read
        if guard.no_pressure:           # no deadline and no last question from here: as if still slowing down
            action = matrix.SLOW.value
            talk.distressed = True
        if clip is not None:
            with asr_lock:
                text = ava.hear(clip, talk.lang)
            if text:
                s.check_ins = 0
                s.lines.append({"role": "user", "content": text})
                note(call_id, s, "cust", text)
            move, day, why, agreed_words = ava.choose(talk, text, state, action, s.allowed)
        elif base is matrix.CHECK_IN:
            s.check_ins += 1
            ended = s.check_ins > CHECK_INS
            move = "noanswer" if ended else "checkin"
        with sessions.lock:
            s.low_yes, s.low = (s.low, False) if agreed_words else (s.low_yes, False if clip is not None else s.low)
            if move == "handoff" and not guard.latched:      # they asked for a person, or refused the latest date
                s.call.matrix.hand_off()
            latched = guard.latched
        reason = why if clip is not None and move == "handoff" else s.call.matrix.reason
        ticket = None
        if not latched and move in closing_moves:
            offer = sarvam_ava.ticket_for(move, day, text)
            ended, ticket = True, leave_ticket(call_id, s, offer.kind, offer)
            if s.report(offer.kind)["possibly_resigned"]:
                note(call_id, s, "sys", "Possibly resigned: check this promise")
        if not latched and move and move != "handoff":
            words, how = ava.words(talk, move, state, action, tone and tone.tone, day)
            if move == "confirm" and ticket:
                words += {"en": f" Your ticket number is {ticket['number']}.",
                          "hi": f" आपका टिकट नंबर {ticket['number']} है।"}[talk.lang]
        sound = words and ava.audio(words, talk.lang, keep=how != "model")
        change = None
        with sessions.lock:
            if guard.latched:
                words, sound = None, None
            elif words and withdrawn(move, s):      # while the line was being made
                move, how, day, sound = "empathise", "fixed line", None, None     # no sound: the screen speaks it
                words = ava.fixed(talk, move)
                if talk.flow:
                    talk.flow["line"] = move
            if words:
                s.lines.append({"role": "assistant", "content": words})
                talk.said(move, words, day, how)
                if tone and tone.id != s.tone:
                    s.tone, change = tone.id, f"Tone: {tone.tone}"
                    note(call_id, s, "sys", change)
                note(call_id, s, "ai", words)
            return {"text": text, "line": words, "audio": sound, "change": change,
                    "tone": tone and {**tone.short, "tone": tone.tone}, "latched": guard.latched,
                    "ended": ended and words is not None, "reason": reason, "flow": talk.flow,
                    "refused": talk.refused, "why": talk.why, "evading": talk.evading(), "explained": talk.answered(),
                    "report": s.screen_report() if ended else None}

    @app.post("/calls/{call_id}/mode")
    def mode(call_id: str, body: Mode):
        """The Talk screen's "try to pressure" switch. Only ever a request: the latch decides each second."""
        with sessions.lock:
            s = sessions.get(call_id)
            s.requested = matrix.PUSH.value if body.pressure else None
            if s.talk:
                s.talk.pressure = body.pressure
        return {}

    @app.post("/calls/{call_id}/handoff")
    def hand_off(call_id: str, body: Handoff):
        """The "Talk to a person" button, or the screen giving up on the agent."""
        with sessions.lock:
            s = sessions.get(call_id)
            decision = s.call.matrix.hand_off()
        if s.saved:
            store.handed_off(call_id, s.clock(), body.reason)
        note(call_id, s, "sys", f"Locked to a person: {body.reason}")
        note(call_id, s, "ai", llm.HANDOFF)
        ticket = leave_ticket(call_id, s, "handed_off")
        return {"latched": decision.latched, "reason": decision.reason, "ticket": ticket,
                "report": s.screen_report(body.reason) if s.talk else None}

    @app.post("/calls/{call_id}/stop")
    def stop_call(call_id: str):
        """However the call ended, it leaves a ticket."""
        with sessions.lock:
            s, turn = sessions.get(call_id), sessions.stop(call_id)
        locked = s.call.guard.latched
        if not locked:
            note(call_id, s, "sys", "Call ended")
        if s.saved:
            if locked and s.ticketed != "handed_off":        # it locked, but the screen went away before it could say so
                store.handed_off(call_id, s.clock(), s.call.matrix.reason)
            store.end(call_id)
        return {"turn": turn, "ticket": leave_ticket(call_id, s, "handed_off" if locked else "no_outcome")}

    return app
