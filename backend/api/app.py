"""The Lucent backend API. Routes only pass requests on; every action a call returns has already been
through the safety latch (lucent/latch.py). No audio is saved. Errors look like {"error": "..."}.
"""
import asyncio
import base64
import threading
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.sessions import Sessions, samples
from lucent import llm, matrix


class Line(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Said(BaseModel):
    audio: str                  # base64 of 16 kHz float32
    history: list[Line] = []


class Seconds(BaseModel):
    inputs: list[Literal[tuple([*matrix.INPUTS, *matrix.SKIPPED])]]


def create_app(det, tagger=None, recognizer=None):
    app = FastAPI(title="Lucent")
    sessions = Sessions(det, tagger)
    asr_lock = threading.Lock()         # its own lock: recognition never delays the per-second updates

    def error(status, message):
        return JSONResponse({"error": message}, status_code=status)

    app.add_exception_handler(StarletteHTTPException, lambda request, e: error(e.status_code, e.detail))
    app.add_exception_handler(ValueError, lambda request, e: error(400, str(e)))
    app.add_exception_handler(KeyError, lambda request, e: error(404, f"no such call: {e.args[0]}"))
    app.add_exception_handler(llm.ReplyError, lambda request, e: error(503, str(e)))
    app.add_exception_handler(Exception, lambda request, e: error(500, f"{type(e).__name__}: {e}"))

    @app.get("/health")
    def health():
        return {"engine": det.name, "encoder": det.encoder, "device": det.dev, "m": det.m,
                "gru": hasattr(det, "gru"), "tagger": tagger is not None,
                "recognizer": getattr(recognizer, "name", None)}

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
        return matrix.rows(crying=sessions.cry is not None)

    @app.post("/matrix/run")
    def matrix_run(body: Seconds):
        return {"seconds": matrix.run(body.inputs)}

    # ---- calls: audio in, one record per second out ----

    @app.post("/calls")
    def start_call(vulnerable: bool = False, pushy: bool = False):
        return {"id": sessions.start(vulnerable, pushy), "greeting": llm.GREETING, "handoff": llm.HANDOFF, **health()}

    @app.post("/calls/{call_id}/audio")
    async def call_audio(call_id: str, request: Request):
        body = await request.body()

        def work():
            with sessions.lock:
                return {"records": sessions.get(call_id).feed(body)}

        return await asyncio.to_thread(work)

    @app.post("/calls/{call_id}/asked")
    def asked(call_id: str):
        """The agent finished a question: silence from here counts."""
        with sessions.lock:
            sessions.get(call_id).call.asked()
        return {}

    @app.post("/calls/{call_id}/reply")
    def reply(call_id: str):
        """The agent's next line, in the tone the matrix chose. A locked call gets none: the model is not asked,
        and a line it was already writing is thrown away."""
        if recognizer is None:
            raise HTTPException(503, "speech recognition is not set up: run python -m lucent.asr")
        with sessions.lock:
            s = sessions.get(call_id)
            guard, tone = s.call.guard, s.call.matrix.tone
            clip = None if guard.latched else s.unanswered()
        text, line = "", None
        if clip is not None:
            with asr_lock:
                text = recognizer.text(clip)
            if text:
                s.lines.append({"role": "user", "content": text})
            if not guard.latched:
                line = llm.reply(s.lines, tone.tone) if text else llm.NOT_HEARD
        elif tone is matrix.CHECK_IN:
            line = llm.CHECK_IN
        with sessions.lock:
            if guard.latched:
                line = None
            if line:
                s.lines.append({"role": "assistant", "content": line})
            return {"text": text, "line": line, "tone": tone and tone.short, "latched": guard.latched,
                    "reason": guard.reason}

    @app.post("/calls/{call_id}/handoff")
    def hand_off(call_id: str):
        """The "Talk to a person" button, or the screen giving up on the agent."""
        with sessions.lock:
            decision = sessions.get(call_id).call.matrix.hand_off()
        return {"latched": decision.latched, "reason": decision.reason}

    @app.post("/calls/{call_id}/stop")
    def stop_call(call_id: str):
        with sessions.lock:
            return {"turn": sessions.stop(call_id)}

    return app
