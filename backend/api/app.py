"""The Lucent backend API. Routes only check the input and call `lucent/`; every action a route can
return has already been through the safety latch there.

Errors always look like {"error": "..."}. Requests are logged with their time. No audio is saved
unless the server was started with --save-audio, which also logs what each reply was heard as. With a
database (db=), each call's lines, readings and ticket are saved; its audio never is.
"""
import asyncio
import base64
import io
import json
import logging
import queue
import threading
import time
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Literal

import numpy as np
import soundfile as sf
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, StrictBool
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.live import Hub, Runner
from api.sessions import PUSH, STUCK_LIMIT, Sessions
from lucent import agent, closing, profiles, tickets
from lucent.asr import LANGUAGES
from lucent.dialog import LINES
from lucent.pipeline import SR, Call
from lucent.tone import tone_for

log = logging.getLogger("lucent")
NEVER_PLAY = ("bhavvani", "omg", "nonspeech7k", "emota")    # docs/DEMO.md
MAX_FILE_BYTES = 50 * 1024 * 1024
ANGRY_SECONDS = 2       # a collector clip with this many angry speaking seconds is flagged
ROOT = Path(__file__).resolve().parent.parent


class Mode(BaseModel):
    pressure: StrictBool


class Promise(BaseModel):
    """A promise to pay, as the desk records it. Kept in a JSON file: a demo, not a database."""
    id: str
    borrowerId: str
    amount: float
    due: str
    status: Literal["open", "kept", "broken", "needs human"]
    words: str
    recordedBy: str
    callId: str
    second: float | None = None
    state: str | None = None
    excerpt: list[tuple[str, str]] = []


def restricted(name):
    """A file or folder in the name starts with a restricted dataset's name."""
    return any(part.startswith(NEVER_PLAY) for part in Path(name.lower()).parts)


def decode(data, name=""):
    """File bytes -> 16 kHz mono float32, or ValueError."""
    import soundfile as sf
    from phone_sim import resample
    if restricted(name):
        raise ValueError(f"refused: {name} is from a dataset that must never be played (docs/DEMO.md)")
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("file is over 50 MB")
    try:
        x, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    except Exception as e:  # noqa: BLE001
        raise ValueError("not an audio file this server can read (WAV, FLAC, OGG, MP3)") from e
    x = x.mean(axis=1)
    return x if sr == SR else resample(x, sr, SR)


def as_wav(x):
    import soundfile as sf
    buffer = io.BytesIO()
    sf.write(buffer, x, SR, format="WAV")
    return buffer.getvalue()


def create_app(det, tagger=None, wav=None, mic=False, requested=None, save_audio=False, runs_dir=ROOT / "data" / "runs",
               recognizer=None, store=ROOT / "data" / "promises.json", voice=None, judge=None,
               customers=closing.CUSTOMERS, today=date.today, db=None):
    app = FastAPI(title="Lucent", version="1")
    sessions = Sessions(det, tagger, customers)
    hub = Hub()
    runner = Runner(det, hub, Path(runs_dir), tagger=tagger, wav=wav, mic=mic, requested=requested,
                    save_audio=save_audio, model_lock=sessions.lock)
    app.state.sessions, app.state.runner = sessions, runner
    asr_lock, store_lock = threading.Lock(), threading.Lock()
    app.state.audio = None if wav is None else as_wav(wav)

    def error(status, message):
        return JSONResponse({"error": message}, status_code=status)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, e):
        return error(e.status_code, str(e.detail))

    @app.exception_handler(RequestValidationError)
    async def invalid(request, e):
        return error(422, "; ".join(f"{'.'.join(map(str, d['loc'][1:]))}: {d['msg']}" for d in e.errors()))

    @app.exception_handler(ValueError)
    async def bad_value(request, e):
        return error(400, str(e))

    @app.exception_handler(KeyError)
    async def unknown_call(request, e):
        return error(404, f"no such call: {e.args[0]}")

    @app.middleware("http")
    async def timed(request: Request, call_next):
        t0 = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception as e:  # noqa: BLE001 - the same shape, never a stack trace to the browser
            log.exception("%s %s failed", request.method, request.url.path)
            return error(500, f"{type(e).__name__}: {e}")
        log.info("%s %s %s %.0f ms", request.method, request.url.path, response.status_code,
                 1000 * (time.perf_counter() - t0))
        return response

    @app.get("/health")
    def health():
        return {"ok": True, "engine": det.name, "encoder": det.encoder, "device": det.dev, "m": det.m,
                "gru": hasattr(det, "gru"), "tagger": tagger is not None,
                "recognizer": getattr(recognizer, "name", None),
                "voice": getattr(voice, "name", None)}

    # ---- calls whose audio comes over the API ----

    @app.post("/calls")
    def start_call(vulnerable: bool = False, pushy: bool = False, borrower: str | None = None,
                   save: bool = True, phone: bool | None = None):
        """save=0: a test of the voice only, no ticket. phone: the telephone-line step, on or off."""
        runner.end()        # the desk run and these calls share one model
        who = None
        if borrower:
            who = next((b for b in borrowers() if b.borrower_id == borrower), None)
            if who is None:
                raise HTTPException(404, f"no such borrower: {borrower}")
        if db and save:      # a person is already handling them: Ava does not call until the ticket is closed
            name = who.name if who else closing.customer(path=customers)["name"]
            number = db.person_ticket(name)
            if number:
                raise HTTPException(409, f"ticket #{number} is open and a person is handling this. Close it first.")
        call_id = sessions.start(vulnerable, pushy, borrower=who, today=today, phone=phone)
        s = sessions.get(call_id)
        if db and save:
            s.saved = True
            db.start(call_id, s.record["name"], s.record["amount"], det.name)
        return {"id": call_id, "saving": s.saved, **health()}

    # ---- borrowers and tickets ----

    def borrowers():
        """From the database; without it, the same made-up rows from the code."""
        return (db and db.borrowers()) or list(profiles.BORROWERS)

    @app.get("/borrowers")
    def all_borrowers():
        hidden = ("greeting", "notes")          # Ava's, not the screen's
        return [{**{k: v for k, v in asdict(b).items() if k not in hidden},
                 "traits": profiles.traits(b), "changes": profiles.changes(b)} for b in borrowers()]

    @app.get("/tickets")
    def all_tickets():
        """The soonest due first. null = nothing is being saved."""
        rows = db.tickets() if db else None
        return None if rows is None else [tickets.shown(t) for t in rows]

    @app.post("/tickets/{number}/close")
    def close_ticket(number: int):
        closed = db.close_ticket(number) if db else None
        if closed is None:
            raise HTTPException(503, "not saved: start the database with docker compose up -d db")
        if not closed:
            raise HTTPException(404, f"no such ticket: {number}")
        return {}

    def leave_ticket(call_id, s):
        """The one ticket a saved call ends in. Asking again does nothing."""
        if not s.saved or s.ticketed:
            return
        s.ticketed = True
        kind = tickets.kind_of(s.outcome)
        words = next((text for who, text in reversed(s.history) if who == "borrower"), "")
        report = {k: v for k, v in s.report().items() if k not in ("conversation", "ticket")}
        person = tickets.TYPES[kind][2] or s.state in ("distressed", "resigned") or s.mismatch is not None
        saved = db.ticket(call_id, s.record["name"], s.record["amount"], kind, words, s.state, person,
                          tickets.close_by(kind, s.agreed, datetime.now()), report)
        s.ticket = saved and tickets.shown(saved)

    def handed_over(call_id, s, why):
        s.outcome = f"handed to a person: {why}"
        if s.saved:
            db.handed_off(call_id, s.clock(), s.report()["lock"] or why)

    @app.post("/calls/{call_id}/audio")
    async def call_audio(call_id: str, request: Request):
        body = await request.body()

        def work():
            with sessions.lock:
                s = sessions.get(call_id)
                records = s.feed(body)
            for r in records if s.saved else ():
                db.second(call_id, r)
            return {"records": records}

        return await asyncio.to_thread(work)

    @app.post("/calls/{call_id}/asked")
    def asked(call_id: str):
        """The agent finished a question: silence from here counts."""
        with sessions.lock:
            sessions.get(call_id).call.asked()
        return {}

    @app.post("/calls/{call_id}/mode")
    def mode(call_id: str, body: Mode):
        """"Pressure more" or "calm down". Pressure is only ever a request: the latch decides each second."""
        with sessions.lock:
            sessions.get(call_id).requested = PUSH if body.pressure else None
        return {}

    def check_language(lang):
        if lang not in LANGUAGES:
            raise ValueError(f"lang must be one of {', '.join(LANGUAGES)}")

    def spoken(call_id, s, line_id, lang, day=None):
        """The words for this line and their audio. audio is None when the desk should play its own file
        for the fixed line: no voice service, or it failed."""
        move = line_id.rsplit("_", 1)[0]
        closes = line_id in closing.TEXT
        amount = s.record["amount"]
        fixed = LINES[line_id]["text"].replace("{amount}", closing.spoken_amount(amount, lang)) if not closes else None
        tone, speed = tone_for(s.state, s.action, s.traits)
        if closes:
            words, how = closing.TEXT[line_id].format(date=day and closing.spoken_date(day, lang),
                                                      amount=closing.spoken_amount(amount, lang)), "fixed line"
            if move == "confirm" and s.ticket:
                words += {"en": f" Your ticket number is {s.ticket['number']}.",
                          "hi": f" आपका टिकट नंबर {s.ticket['number']} है।"}[lang]
        else:
            words, how = agent.word(voice, line_id, lang, s.state, s.action, s.history, amount,
                                    s.record.get("notes", ""), tone)
        sound = None
        if voice is not None:
            try:
                sound = base64.b64encode(voice.speech(words, lang, keep=how != "model")).decode()
            except Exception as e:  # noqa: BLE001 - no internet or no credits must not end the call
                log.warning("no speech from %s: %s", voice.name, type(e).__name__)
                how = f"fixed line: {type(e).__name__}"
                words = words if closes else fixed
        s.history.append(("ava", words))
        if s.saved:
            db.line(call_id, s.clock(), "ai", words)
        s.asked_line(line_id, words, how)
        if move not in ("repeat", "thank"):
            s.last = move
            s.proposed = (day if move in ("readback", "final")
                          else closing.proposed(move, today(), s.record["latest_date"]))
        s.offered = s.offered or move == "lastdate"
        asks = move in closing.ASKING if closes else LINES[line_id]["asks"]
        return {"line": line_id, "say": words, "audio": sound, "asks": asks, "worded_by": how, "speed": speed}

    @app.post("/calls/{call_id}/open")
    def opening(call_id: str, lang: str = "hi"):
        """Greeting, consent notice and first question. Always the fixed line."""
        check_language(lang)
        with sessions.lock:
            s = sessions.get(call_id)
        return spoken(call_id, s, f"open_{lang}", lang)

    @app.post("/calls/{call_id}/reply")
    def reply(call_id: str, lang: str = "hi"):
        """What Ava says now: after a finished turn, or once when the call has locked."""
        check_language(lang)
        nothing = {"line": None}
        with sessions.lock:
            s = sessions.get(call_id)
            if recognizer is None:
                raise HTTPException(503, "speech recognition is not set up: run python -m lucent.asr small")
            clip = s.unanswered()
            if s.ended or s.dialog.handed or (clip is None and not s.call.guard.latched):
                return nothing
        text = ""
        if clip is not None:
            with asr_lock:      # its own lock: recognition never delays the per-second updates
                try:
                    text = recognizer.text(clip, lang)
                except Exception as e:  # noqa: BLE001 - Ava asks them to repeat
                    log.warning("speech recognition failed: %s", type(e).__name__)
        # The model reads every reply: asking to stop or for a person counts whatever Ava said last. The other
        # labels only count as an answer when her last line asked something. Words never reach the latch.
        asked_in = s.question or next((words for who, words in reversed(s.history) if who == "ava"), None)
        said_label = agent.judge(judge or voice, asked_in, text)
        label = said_label if s.question else None
        if s.soft and label not in s.soft:
            label = None
        if said_label == "call_back":       # their own request: it counts whatever Ava asked
            label = said_label
        day = agent.pay_date(voice, text, today()) if label == "date" else None
        if save_audio and clip is not None:
            keep_clip(call_id, clip, text, said_label)
        with sessions.lock:
            if s.ended or s.dialog.handed:      # another request handed off while this one was being read
                return nothing
            fair = s.judged(label)
            path = []      # the graph's boxes for this turn; stays empty when the handoff was chosen outside it
            answer = s.dialog.reply(text, lang, s.state, s.action, s.allowed, s.call.guard.latched,
                                    s.requested == PUSH, label=said_label)
            if not answer["handoff"]:
                move = closing.decide(label, day, path=path, state=s.state, asked=s.proposed,
                                      offered=s.offered, action=s.action,
                                      today=today(), latest=s.record["latest_date"], last=s.last)
                stuck = False
                if not move:
                    if s.final_asked and s.last == "final":     # asked once more only if nothing was heard
                        if not text and not s.stuck > STUCK_LIMIT:
                            s.stuck += 1
                            move = "final", s.record["latest_date"], "nothing heard: the last question again"
                        else:
                            move = "bye", None, "the last question was not agreed to"
                    else:
                        stuck = s.going_nowhere(answer["line"], fair)
                elif move[0] not in closing.ENDING and move[0] != "refused":
                    stuck = s.going_nowhere(f"{move[0]}_{lang}", fair)
                if stuck:
                    move = (("bye", None, "the last question was not agreed to") if s.final_asked else
                            closing.stalled(state=s.state, action=s.action, latest=s.record["latest_date"],
                                            today=today()))
                if move:
                    name, day, why = move
                    answer.update(line=f"{name}_{lang}", why=why)
                    s.final_asked = s.final_asked or name == "final"
                    if name == "refused":
                        answer["handoff"] = s.dialog.handed = True
                    elif name in closing.ENDING:
                        s.ended, s.outcome = True, closing.ENDING[name]
                        s.agreed = day if name == "confirm" else None
            agreed = label == "yes" or (label == "date" and day is not None)
            mismatch = s.words_and_voice(agreed)
            if answer["handoff"]:
                handed_over(call_id, s, answer["why"])
        if text:
            s.history.append(("borrower", text))
            if s.saved:
                db.line(call_id, s.clock(), "cust", text)
        if s.ended or answer["handoff"]:
            leave_ticket(call_id, s)        # before her line: a confirmation says the ticket number
        said = spoken(call_id, s, answer["line"], lang, day)
        s.states.append(s.state)
        flow = {"heard": text, "read_as": said_label, "path": path, "line": answer["line"].rsplit("_", 1)[0],
                "why": answer["why"], "handoff": answer["handoff"],
                "unanswered": len(s.dodges), "stuck": s.stuck}
        return {**answer, **said, "flow": flow, "text": text, "state": s.state, "ended": s.ended, "report": s.report(),
                "evading": {"question": s.avoided, "why": s.dodges}
                           if len(s.dodges) >= agent.UNANSWERED_FLAG else None,
                "explained": s.checklist(), "mismatch": mismatch}

    @app.post("/calls/{call_id}/handoff")
    def hand_off(call_id: str, lang: str = "hi"):
        """The "Talk to a person" button: final, like any handoff."""
        check_language(lang)
        with sessions.lock:
            s = sessions.get(call_id)
            if s.ended or s.dialog.handed:
                return {"line": None}
            s.dialog.handed = True
            s.hand_off("asked for a person")
            handed_over(call_id, s, "asked for a person")
        leave_ticket(call_id, s)
        said = spoken(call_id, s, f"handoff_{lang}", lang)
        return {**said, "handoff": True, "why": "asked for a person", "ended": False, "report": s.report()}

    def keep_clip(call_id, clip, text, label):
        """--save-audio only: what was sent for transcription and what came back, to check a wrong transcript."""
        folder = Path(runs_dir) / "clips"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{time.strftime('%H%M%S')}_{call_id}_{time.time_ns() % 1000000}.wav"
        sf.write(path, clip, SR)
        log.info("%s heard %r label=%s clip=%s", call_id, text, label, path.name)

    @app.post("/calls/{call_id}/stop")
    def stop_call(call_id: str):
        with sessions.lock:
            s, turn = sessions.get(call_id), sessions.stop(call_id)
        if s.saved:
            if s.call.guard.latched and s.outcome is None:      # it locked, but the screen went before saying so
                handed_over(call_id, s, s.call.guard.reason)
            leave_ticket(call_id, s)
            db.end(call_id)
        return {"turn": turn}

    # ---- the desk's live line ----

    @app.post("/start")
    def start_live():
        runner.start()
        return {}

    @app.post("/stop")
    def stop_live():
        runner.end()
        return {}

    @app.get("/audio")
    def live_audio():
        if app.state.audio is None:
            raise HTTPException(404, "the live line is not playing a file")
        return Response(app.state.audio, media_type="audio/wav")

    @app.post("/audio")
    async def upload(request: Request, name: str = ""):
        x = decode(await request.body(), name)
        await asyncio.to_thread(runner.end)
        runner.wav, app.state.audio = x, as_wav(x)
        return {"seconds": round(len(x) / SR, 1)}

    @app.get("/events")
    async def events(request: Request):
        q = hub.add()

        async def stream():
            try:
                idle = 0.0
                while not await request.is_disconnected():
                    try:
                        yield f"data: {json.dumps(q.get_nowait())}\n\n"
                        idle = 0.0
                    except queue.Empty:
                        await asyncio.sleep(0.1)
                        idle += 0.1
                        if idle >= 10:
                            idle = 0.0
                            yield ": keep-alive\n\n"
            finally:
                hub.drop(q)

        return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    # ---- promises to pay ----

    def promises():
        path = Path(store)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

    @app.get("/promises")
    def list_promises():
        return promises()

    @app.post("/promises")
    def save_promise(body: Promise):
        """Adds the promise, or replaces the one with the same id."""
        with store_lock:
            kept = [p for p in promises() if p["id"] != body.id] + [body.model_dump()]
            Path(store).parent.mkdir(parents=True, exist_ok=True)
            Path(store).write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
        return {}

    # ---- collector conduct (advisory: it never touches a latch) ----

    @app.post("/collector/tone")
    async def collector_tone(request: Request, name: str = ""):
        x = decode(await request.body(), name)

        def work():
            with sessions.lock:
                records = Call(det).feed(x)
            angry = sum(r["speech"] and r["reading"]["state"] == "angry" for r in records)
            return {"tone": "pressuring" if angry >= ANGRY_SECONDS else "respectful", "angry_seconds": int(angry),
                    "spoken_seconds": int(np.sum([r["speech"] for r in records]))}

        return await asyncio.to_thread(work)

    return app
