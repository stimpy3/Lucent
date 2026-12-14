"""Talking over Ava on a real phone call (phone/__main__.py), with a stand-in line and backend."""
import asyncio
from types import SimpleNamespace

import numpy as np
import pytest

from phone import __main__ as phone
from phone.barge import Interruption

LOUD, QUIET = b"\x00\x20" * 160, bytes(320)         # one 20 ms frame each
STARTS = 15                                         # loud frames that stop her: 0.3 s


@pytest.fixture(autouse=True)
def no_echo_wait(monkeypatch):
    monkeypatch.setattr(phone, "ECHO_S", 0)


@pytest.mark.parametrize("sample, stops", [(899, False), (900, True), (-900, True), (0, False)])
def test_the_level_that_counts_as_talking(sample, stops):
    frame = np.full(160, sample, "<i2").tobytes()
    ear = Interruption(rms=900, frames=1)
    assert ear.hear(frame) == stops


def test_the_default_is_three_tenths_of_a_second():
    ear = Interruption()
    assert [ear.hear(LOUD) for _ in range(STARTS)] == [False] * (STARTS - 1) + [True]


class Line:
    """The SIP call: what is played to the caller lasts until it is cut or `done` is set."""

    def __init__(self):
        self.rx, self.closed, self.played, self.cuts = asyncio.Queue(), False, [], 0
        self.done, self.hung = asyncio.Event(), False

    def play(self, audio):
        self.played.append(audio)

    async def drained(self):
        await self.done.wait()

    def cut(self):
        self.cuts += 1
        self.done.set()

    def hang_up(self):
        self.hung = True


def a_talk(barge_in=True, fail=(), tts_wait=None, reply=None):
    """-> (talk, line, what was posted to the backend)."""
    line, posted, log = Line(), [], []

    async def tts(text, speed):
        if tts_wait:
            await tts_wait.wait()
        return text.encode()

    talk = phone.Talk(line, None, SimpleNamespace(barge_in=barge_in, barge_rms=900, borrower=None, lang="en"), log.append, tts)
    talk.logged = log

    async def post(path, **kwargs):
        posted.append((path, kwargs.get("content")))
        if path in fail:
            raise RuntimeError("the backend did not answer")
        if path == "reply":
            return reply
        return {"records": []} if path == "audio" else {"ticket": None}

    talk.post = post
    return talk, line, posted


async def settle(line=None):
    """Let the listener take every frame waiting for it, and what follows from that."""
    while line and not line.rx.empty():
        await asyncio.sleep(0)
    for _ in range(100):
        await asyncio.sleep(0)


def paths(posted):
    return [path for path, _ in posted]


def speaking(frames, final=False, **kwargs):
    """Ava says a line while the caller sends `frames`; then the line ends by itself if nothing cut it."""
    async def run():
        talk, line, posted = a_talk(**kwargs)
        listener = asyncio.ensure_future(talk.listen())
        said = asyncio.ensure_future(talk.say("hello", 1.0, final=final))
        await settle()
        for frame in frames:
            line.rx.put_nowait(frame)
        await settle(line)
        was_cut = bool(line.cuts)
        line.done.set()
        await asyncio.wait_for(said, 2)
        talk.over = True
        line.rx.put_nowait(QUIET)
        await asyncio.wait_for(listener, 2)
        return talk, line, posted, was_cut

    return asyncio.run(run())


def test_an_ordinary_line_is_cut_and_the_backend_told_once():
    talk, line, posted, was_cut = speaking([LOUD] * 60)
    assert was_cut and line.cuts == 1 and paths(posted).count("interrupted") == 1
    assert "(the caller talked over Ava)" in talk.logged and not talk.mute


@pytest.mark.parametrize("frames", [[LOUD] * (STARTS - 1), [QUIET] * 60, ([LOUD] * (STARTS - 1) + [QUIET]) * 4],
                         ids=["a short word", "silence", "bursts with gaps"])
def test_less_than_that_does_not_stop_her_or_reach_the_backend(frames):
    _, _, posted, was_cut = speaking(frames)
    assert not was_cut and posted == []


def test_the_opening_goodbye_and_handoff_lines_are_never_cut():
    _, _, posted, was_cut = speaking([LOUD] * 60, final=True)
    assert not was_cut and posted == []


def test_no_barge_in_turns_it_off():
    _, _, posted, was_cut = speaking([LOUD] * 60, barge_in=False)
    assert not was_cut and posted == []


def test_the_half_second_before_the_cut_reaches_the_backend():
    """So the first word is not lost: 25 kept frames, then what follows, as 16 kHz float32."""
    _, _, posted, _ = speaking([QUIET] * 40 + [LOUD] * STARTS + [LOUD])
    assert paths(posted) == ["interrupted", "audio"]
    sent = np.frombuffer(posted[1][1], "<f4")
    assert len(sent) == (phone.KEEP_FRAMES + 1) * 320
    assert np.abs(sent[:3000]).max() < 0.01 and np.abs(sent[-3000:]).max() > 0.2


def test_a_cut_that_cannot_be_reported_still_sends_the_audio():
    talk, _, posted, was_cut = speaking([LOUD] * 60, fail=("interrupted",))
    assert was_cut and "audio" in paths(posted) and "handoff" not in paths(posted)
    assert any("not reported" in line for line in talk.logged)


def test_a_caller_who_starts_while_the_line_is_being_made_never_hears_it():
    async def run():
        ready = asyncio.Event()
        talk, line, posted = a_talk(tts_wait=ready)
        listener = asyncio.ensure_future(talk.listen())
        said = asyncio.ensure_future(talk.say("hello", 1.0))
        await settle()
        for _ in range(STARTS):
            line.rx.put_nowait(LOUD)
        await settle(line)
        ready.set()
        await asyncio.wait_for(said, 2)
        talk.over = True
        line.rx.put_nowait(QUIET)
        await asyncio.wait_for(listener, 2)
        return line, posted

    line, posted = asyncio.run(run())
    assert line.played == [] and "interrupted" in paths(posted)


def test_the_next_line_can_be_cut_again():
    async def run():
        talk, line, posted = a_talk()
        listener = asyncio.ensure_future(talk.listen())
        for _ in range(2):
            line.done.clear()
            said = asyncio.ensure_future(talk.say("hello", 1.0))
            await settle()
            for _ in range(STARTS):
                line.rx.put_nowait(LOUD)
            await asyncio.wait_for(said, 2)
        talk.over = True
        line.rx.put_nowait(QUIET)
        await asyncio.wait_for(listener, 2)
        return line, posted

    line, posted = asyncio.run(run())
    assert line.cuts == 2 and paths(posted).count("interrupted") == 2


@pytest.mark.parametrize("reply, final", [
    ({"line": "Which day suits you?", "ended": False}, False),
    ({"line": "Thank you. Goodbye.", "ended": True}, True),
], ids=["ordinary", "goodbye"])
def test_which_reply_can_be_cut(reply, final):
    async def run():
        full = {"text": "", "latched": False, "change": None, "tone": {"speed": 1.0}, **reply}
        talk, line, _ = a_talk(reply=full)
        answering = asyncio.ensure_future(talk.answer())
        await settle()
        cuttable = talk.talking
        line.done.set()
        await asyncio.wait_for(answering, 2)
        return cuttable

    assert asyncio.run(run()) == (not final)


def test_the_handoff_line_cannot_be_cut():
    async def run():
        talk, line, posted = a_talk()
        talk.handoff = "Connecting you now."
        handing = asyncio.ensure_future(talk.hand_off("safety latch"))
        await settle()
        cuttable, cuts = talk.talking, line.cuts
        line.done.set()
        await asyncio.wait_for(handing, 2)
        return cuttable, cuts, line, posted

    cuttable, cuts, line, posted = asyncio.run(run())
    assert not cuttable and cuts == 1          # the one cut is Ava's own, stopping the line she was on
    assert line.hung and paths(posted) == ["handoff", "stop"]


def test_the_phone_sends_nothing_while_ava_speaks_and_nobody_talks_over():
    _, _, posted, _ = speaking([QUIET] * 200)
    assert posted == []


def test_six_tenths_of_a_second_are_kept_before_a_cut_as_on_the_screens():
    assert phone.KEEP_FRAMES == 30          # 20 ms frames


def level(sample):
    return np.full(160, sample, "<i2").tobytes()


def after_speaking_at(sample):
    ear = Interruption(rms=900, frames=1)
    for _ in range(100):
        ear.learn(level(sample))
    ear.reset()
    return ear


def test_on_a_loud_line_noise_no_longer_stops_her():
    assert Interruption(frames=1).hear(level(1500))
    ear = after_speaking_at(9000)
    assert not ear.hear(level(1500)) and ear.hear(level(9000))


def test_a_soft_caller_still_stops_her():
    assert not Interruption(frames=1).hear(level(700))
    assert after_speaking_at(700).hear(level(700))


@pytest.mark.parametrize("speaking, rms", [(500, 450), (3000, 1000), (20000, 2700)])
def test_the_level_follows_the_voice_within_limits(speaking, rms):
    assert after_speaking_at(speaking).rms == rms


def test_less_than_a_second_of_speech_keeps_the_default():
    ear = Interruption()
    for _ in range(49):
        ear.learn(level(9000))
    ear.reset()
    assert ear.rms == 900


def test_the_call_learns_the_callers_voice_while_it_listens():
    async def go():
        line = Line()
        talk = phone.Talk(line, None, SimpleNamespace(barge_in=True, barge_rms=900), lambda text: None, None)

        async def post(path, **kwargs):
            return {"records": []}
        talk.post = post
        listening = asyncio.ensure_future(talk.listen())
        for _ in range(60):
            line.rx.put_nowait(level(9000))
        while not line.rx.empty():
            await asyncio.sleep(0.01)
        talk.over = True
        await listening
        talk.ear.reset()
        assert talk.ear.rms == 2700
    asyncio.run(go())


@pytest.mark.parametrize("lang, recognizer, speaks", [("en", "Whisper base", True), ("hi", "Sarvam", True),
                                                      ("hi", "Whisper base", False)])
def test_the_phone_call_is_opened_in_its_language(lang, recognizer, speaks):
    async def go():
        talk, line, _ = a_talk()
        talk.args.lang = lang
        asked, said = [], []
        info = {"id": "c1", "handoff": "h", "speed": 1.0, "borrower": "b", "greeting": "g", "recognizer": recognizer}

        async def start(path, params=None):
            asked.append(params["lang"])
            return SimpleNamespace(json=lambda: info)

        async def say(text, speed, final=False):
            said.append(text)
            talk.over = True
            talk.finished.set()
        talk.http, talk.say = SimpleNamespace(post=start), say
        line.hung_up, line.hang_up = asyncio.Event(), lambda: setattr(line, "hung", True)
        await talk.run()
        assert asked == [lang] and said == (["g"] if speaks else [])
        assert speaks or line.hung
    asyncio.run(go())
