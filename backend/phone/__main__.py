"""Answer real phone calls with Ava. From backend/, with the backend (python -m api) already running:

    python -m phone                         # the plain demo borrower
    python -m phone --borrower <id>         # one of the profiles from GET /borrowers

On a phone on the same Wi-Fi, add a SIP account in a softphone (Linphone): username and password anything, domain
<this machine's address>:5090, transport UDP, media encryption OFF. Then call "ava".

The call is run the way the Chats page runs it, through the same backend routes: the phone's audio goes to
/calls/{id}/audio, a pause after the borrower spoke asks /reply, and a
lock hands the call to a person. The reply is spoken with Sarvam's voice when the backend sends it (a Sarvam key is
set), else with Kokoro or the Mac's voice. The microphone is ignored while Ava speaks, as in the browser.
"""
import argparse
import asyncio
import base64
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import wave
from collections import deque

import httpx
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from phone.barge import Interruption
from phone.sip import Phone, own_address

API = os.environ.get("LUCENT_API", "http://127.0.0.1:8765")
SEND_S = 0.5                  # audio goes to the backend in pieces this long, like the browser
ECHO_S = 0.3                  # the room still rings for a moment after the agent stops
KEEP_FRAMES = 25              # 0.5 s of the caller kept while Ava speaks, so an interruption loses no first word
WORDS_PER_MIN = 175           # speed 1.0 of a tone; the tone changes it


TTS_PYTHON = Path(__file__).resolve().parents[2] / ".venv-tts" / (
    "Scripts/python.exe" if sys.platform == "win32" else "bin/python")
TTS_WORKER = Path(__file__).with_name("tts_worker.py")


class Kokoro:
    """Kokoro-82M in its own process, kept loaded: a line takes a second or so, the model loads once."""

    def __init__(self, process):
        self.process, self.busy = process, asyncio.Lock()

    @classmethod
    async def start(cls, voice):
        process = await asyncio.create_subprocess_exec(
            str(TTS_PYTHON), "-I", str(TTS_WORKER), voice, stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        if await asyncio.wait_for(process.stdout.readline(), 120) != b"ready\n":
            raise RuntimeError("the voice did not start")
        return cls(process)

    async def render(self, text, speed):
        """16-bit, 8 kHz audio for the phone line."""
        async with self.busy:
            self.process.stdin.write((json.dumps({"text": text, "speed": speed}) + "\n").encode())
            await self.process.stdin.drain()
            size = int.from_bytes(await self.process.stdout.readexactly(4), "big")
            raw = await self.process.stdout.readexactly(size)
        x = np.frombuffer(raw, "<i2").astype(np.float32)
        return np.clip(resample_poly(x, 1, 3), -32768, 32767).astype("<i2").tobytes()      # 24 kHz -> 8 kHz

    def stop(self):
        self.process.terminate()


async def mac_voice(text, speed, name):
    """Ava's line as 16-bit, 8 kHz audio, from the Mac's own voice."""
    with tempfile.TemporaryDirectory() as folder:
        said, converted = f"{folder}/a.aiff", f"{folder}/a.wav"
        run = await asyncio.create_subprocess_exec(
            "say", "-v", name, "-r", str(round(WORDS_PER_MIN * speed)), "-o", said,
            stdin=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        await run.communicate(text.encode())
        run = await asyncio.create_subprocess_exec(
            "afconvert", "-f", "WAVE", "-d", "LEI16@8000", "-c", "1", said, converted,
            stderr=asyncio.subprocess.DEVNULL)
        await run.wait()
        with wave.open(converted) as w:
            return w.readframes(w.getnframes())


def phone_audio(sound):
    """The backend's base64 WAV -> 16-bit, 8 kHz audio for the phone line."""
    x, rate = sf.read(io.BytesIO(base64.b64decode(sound)), dtype="int16", always_2d=True)
    x = resample_poly(x[:, 0].astype(np.float32), 8000, rate)
    return np.clip(x, -32768, 32767).astype("<i2").tobytes()


class Talk:
    """One phone call from its start to its end."""

    def __init__(self, call, http, args, log, tts):
        self.call, self.http, self.args, self.log, self.tts = call, http, args, log, tts
        self.id, self.handoff, self.speed, self.handoff_audio = "", "", 1.0, None
        self.over, self.busy, self.turn, self.mute = False, False, False, False
        self.finished = asyncio.Event()          # the call has really ended: last line said, ticket left, hung up
        self.talking, self.cut_in = False, False                     # Ava can be cut off only in an ordinary line
        self.ear = Interruption(args.barge_rms)

    async def post(self, path, **kwargs):
        reply = await self.http.post(f"/calls/{self.id}/{path}", **kwargs)
        reply.raise_for_status()
        return reply.json()

    async def say(self, text, speed, final=False, sound=None):
        """Speak one line. Until it ends the caller is not sent to the backend, but a caller who talks over an ordinary
        line cuts it off. A final line (the opening, goodbye, hand-off) is always heard to the end."""
        self.mute, self.cut_in = True, False
        self.talking = self.args.barge_in and not final
        self.ear.reset()
        self.log(f"Ava: {text}")
        audio = phone_audio(sound) if sound else await self.tts(text, speed)
        if not self.cut_in:                                          # the caller may have started while it was made
            self.call.play(audio)
            await self.call.drained()
        self.talking = False
        if self.cut_in:
            self.log("(the caller talked over Ava)")
        else:
            await asyncio.sleep(ECHO_S)

    async def asked(self):
        """After every line, whatever it says: silence counts from here."""
        if not self.over:
            await self.post("asked")
        self.mute = False

    async def finish(self, line=None, speed=1.0, sound=None):
        """The call ends: say the last line if there is one, close the call, hang up."""
        if self.over:
            return
        self.over = True
        try:
            if line:
                await self.say(line, speed, final=True, sound=sound)
            ticket = (await self.post("stop")).get("ticket")
            self.log(f"ended. Ticket: {ticket and (ticket['number'], ticket['label'])}")
        finally:
            self.call.hang_up()
            self.finished.set()

    async def hand_off(self, reason):
        if self.over:
            return
        self.over = True
        self.call.cut()
        self.log(f"LOCKED to a person: {reason}")
        try:
            ticket = (await self.post("handoff", json={"reason": reason})).get("ticket")
            await self.say(self.handoff, self.speed, final=True, sound=self.handoff_audio)
            await self.post("stop")
            self.log(f"ended. Ticket: {ticket and (ticket['number'], ticket['label'])}")
        finally:
            self.call.hang_up()
            self.finished.set()

    async def answer(self):
        self.busy, self.turn = True, False
        try:
            reply = await self.post("reply")
            if self.over:
                return
            if reply["text"]:
                self.log(f"Borrower: {reply['text']}")
            if reply["latched"]:
                return await self.hand_off(reply["reason"])
            if reply["line"] and reply["tone"]:
                if reply["change"]:
                    self.log(reply["change"])
                if reply["ended"]:
                    return await self.finish(reply["line"], reply["tone"]["speed"], reply.get("audio"))
                await self.say(reply["line"], reply["tone"]["speed"], sound=reply.get("audio"))
                await self.asked()
        except Exception as e:                                       # as the browser does: never leave a caller hanging
            self.log(f"the agent could not answer: {e}")
            await self.hand_off(f"the agent could not answer. {e}")
        finally:
            self.busy = False

    def on_record(self, record):
        if self.over:
            return
        if record.get("latched"):
            return asyncio.ensure_future(self.hand_off(record.get("reason") or "safety latch"))
        if record.get("turn"):
            self.turn = True
        quiet = not record.get("speech") and not record.get("skipped")
        no_answer = record.get("red_flag") == "no_response"
        if self.busy or not quiet or not (self.turn or no_answer):
            return
        asyncio.ensure_future(self.answer())

    async def listen(self):
        """The caller's audio to the backend, half a second at a time."""
        pieces, held = [], 0
        recent = deque(maxlen=KEEP_FRAMES)
        while not self.over and not self.call.closed:
            try:
                frame = await asyncio.wait_for(self.call.rx.get(), 0.5)
            except asyncio.TimeoutError:
                continue
            if self.mute:
                recent.append(frame)
                if self.talking and self.ear.hear(frame):               # the caller is talking over Ava
                    self.talking, self.cut_in, self.mute = False, True, False
                    self.call.cut()
                    pieces, held = list(recent), sum(len(f) // 2 for f in recent)
                    recent.clear()
                    try:
                        await self.post("interrupted")
                    except Exception as e:                              # the audio still goes; it just is not counted
                        self.log(f"the interruption was not reported: {e}")
                continue
            recent.clear()
            pieces.append(frame)
            held += len(frame) // 2
            if held < SEND_S * 8000:
                continue
            x = np.frombuffer(b"".join(pieces), "<i2").astype(np.float32) / 32768
            pieces, held = [], 0
            body = resample_poly(x, 2, 1).astype("<f4").tobytes()
            try:
                records = (await self.post("audio", content=body))["records"]
            except Exception as e:
                self.log(f"lost the backend: {e}")
                return await self.hand_off("the connection was lost")
            for record in records:
                self.on_record(record)

    async def run(self):
        flags = {"pushy": 1, "save": 1, "phone": 1, "lang": getattr(self.args, "lang", "en"),
                 **({"borrower": self.args.borrower} if self.args.borrower else {})}
        info = (await self.http.post("/calls", params=flags)).json()
        self.id, self.handoff, self.speed = info["id"], info["handoff"], info["speed"]
        self.handoff_audio = info.get("handoff_audio")
        self.log(f"call {self.id} with {info['borrower']}")
        listener = asyncio.ensure_future(self.listen())
        await self.say(info["greeting"], info["speed"], final=True, sound=info.get("audio"))     # the recording notice: never cut
        await self.asked()
        hung_up = asyncio.ensure_future(self.call.hung_up.wait())
        while not self.finished.is_set() and not hung_up.done():
            await asyncio.sleep(0.1)
        if not self.over:                                            # the caller put the phone down
            self.over = True
            await self.post("stop")
            self.log("the caller hung up")
        elif not self.finished.is_set():                             # hung up while the last line was still being said
            try:
                await asyncio.wait_for(self.finished.wait(), 15)
            except asyncio.TimeoutError:
                pass
        listener.cancel()
        hung_up.cancel()


async def ring(phone, accept, stamp):
    """Wait for the softphone to log in, ring it, and talk when it is answered."""
    stamp("waiting for the phone to log in (open Linphone and keep it on screen) ...")
    for _ in range(240):
        if phone.phone_at:
            break
        await asyncio.sleep(0.5)
    else:
        raise SystemExit("the phone never logged in")
    stamp(f"ringing the phone at {phone.phone_at[0]}:{phone.phone_at[1]} ...")
    try:
        call = await phone.dial()
    except RuntimeError as e:
        raise SystemExit(f"no call: {e}")
    try:
        await accept(call)
    finally:
        call.hang_up()
        call.sender.cancel()


async def serve_rings(http, phone, args, place, stamp, every_s=1.0):
    """Ring the phone when the Call button on the screen asks. place(call, args) talks on the answered call."""
    async def ring_once(asked):
        chosen = argparse.Namespace(**{**vars(args), "lang": asked["lang"],
                                       "borrower": asked["borrower"] or args.borrower})
        stamp("the Call button: ringing the phone ...")
        try:
            call = await phone.dial()
        except RuntimeError as e:
            return stamp(f"no call: {e}")
        try:
            await place(call, chosen)
        except Exception as e:  # noqa: BLE001 - the next press must still work
            stamp(f"the call failed: {e}")
        finally:
            call.hang_up()
            call.sender.cancel()

    ringing = None
    while True:
        busy = bool(phone.calls) or (ringing is not None and not ringing.done())
        try:
            reply = await http.post("/phone/next", json={"logged_in": bool(phone.phone_at), "busy": busy})
            asked = reply.json().get("ring")
        except (httpx.HTTPError, ValueError):
            asked = None                                     # the backend is restarting: ask again
        if asked and not busy:
            ringing = asyncio.ensure_future(ring_once(asked))
        await asyncio.sleep(every_s)


async def main():
    ap = argparse.ArgumentParser(prog="python -m phone")
    ap.add_argument("--borrower", help="a borrower id from GET /borrowers")
    ap.add_argument("--voice", default="af_heart", help="a Kokoro voice (af_heart is a woman's American English)")
    ap.add_argument("--mac-voice", action="store_true", help="the Mac's own voice (Tara) instead of Kokoro")
    ap.add_argument("--no-barge-in", dest="barge_in", action="store_false", help="Ava is not cut off when the caller talks")
    ap.add_argument("--barge-rms", type=int, default=900, help="how loud counts as talking over Ava (16-bit RMS)")
    ap.add_argument("--call-me", action="store_true", help="Ava rings the phone once it has logged in, then the program ends")
    ap.add_argument("--port", type=int, default=5090)
    ap.add_argument("--ip", default=own_address(), help="this machine's address on the phone's network")
    args = ap.parse_args()
    stamp = lambda text: print(text, flush=True)

    async with httpx.AsyncClient(base_url=API, timeout=120) as http:
        async def ready():
            try:
                return (await http.get("/health", timeout=3)).is_success
            except httpx.HTTPError:
                return False

        kokoro = None
        if not args.mac_voice:
            try:
                stamp("loading Ava's voice (Kokoro) ...")
                kokoro = await Kokoro.start(args.voice)
            except Exception as e:
                stamp(f"Kokoro is not available ({e}): it is only needed if the backend sends no audio")

        async def tts(text, speed):
            if kokoro:
                try:
                    return await kokoro.render(text, speed)
                except Exception as e:
                    stamp(f"Kokoro failed ({e}): using the Mac's voice for this line")
            if sys.platform != "darwin":
                stamp("no voice on this machine for that line: set SARVAM_API_KEY, or install Kokoro in .venv-tts")
                return b""
            return await mac_voice(text, speed, "Tara")

        async def accept(call, chosen=args):
            await Talk(call, http, chosen, stamp, tts).run()

        if not await ready():
            raise SystemExit(f"the backend is not running at {API}: start it with python -m api")
        loop = asyncio.get_running_loop()
        _, phone = await loop.create_datagram_endpoint(lambda: Phone(args.ip, args.port, accept, ready, stamp),
                                                       local_addr=("0.0.0.0", args.port))
        stamp(f"Ava answers calls on {args.ip}:{args.port}. In the phone: domain {args.ip}:{args.port}, UDP, "
              f"media encryption off, then call ava. Ctrl+C to stop.")
        try:
            if args.call_me:
                await ring(phone, accept, stamp)
            else:
                await serve_rings(http, phone, args, accept, stamp)
        finally:
            if kokoro:
                kokoro.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
