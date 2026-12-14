"""Sarvam first, then Groq, then Ollama, with stand-ins: nothing is sent anywhere."""
import base64
import io
from datetime import date

import numpy as np
import pytest
import soundfile as sf

from api.ava import Ava, Talk
from lucent import credibility
from lucent import closing, llm, profiles
from lucent.backup import Backup
from phone.__main__ import phone_audio


class Model:
    def __init__(self, name, answer):
        self.name, self.answer, self.asked = name, answer, 0

    def chat(self, messages):
        self.asked += 1
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def test_the_first_model_that_answers_wins():
    down, empty, up, unused = (Model("a", OSError()), Model("b", ""), Model("c", "yes"), Model("d", "no"))
    assert Backup(down, empty, None, up, unused).chat([]) == "yes" and unused.asked == 0


def test_the_last_error_is_raised_when_none_answers():
    with pytest.raises(OSError):
        Backup(Model("a", ValueError()), Model("b", OSError())).chat([])


@pytest.mark.parametrize("lang, local_words", [("en", True), ("hi", False)])
def test_ollama_words_a_line_in_english_only(lang, local_words):
    local = Model("Ollama", "When could you pay it?")
    ava = Ava(Model("Sarvam", OSError()), spare=Model("Groq", OSError()), local=local)
    words, how = ava.words(Talk(lang, None, False), "empathise", "calm", "continue", None)
    assert (how == "model") is local_words and bool(local.asked) is local_words and words


def test_the_judge_order_is_groq_sarvam_ollama():
    groq = Model("Groq", "yes")
    assert Ava(Model("Sarvam", "no"), groq, groq, llm.Local()).judge.name == "Groq > Sarvam > Ollama"


def test_the_backends_wav_becomes_phone_audio():
    wav = io.BytesIO()
    sf.write(wav, np.zeros(24000, np.int16), 24000, format="WAV", subtype="PCM_16")
    assert len(phone_audio(base64.b64encode(wav.getvalue()))) == 8000 * 2


def test_ava_is_told_one_date_and_none_once_distressed():
    priya = next(b for b in profiles.BORROWERS if b.borrower_id == "priya")
    talk = Talk("en", priya, False)
    asked, latest = (closing.spoken_date(day, "en") for day in (talk.asked, talk.latest))
    assert asked in talk.dates() and latest not in talk.dates()
    talk.said("lastdate", "...")        # once the later date has been offered, that is the one on the table
    assert latest in talk.dates() and asked not in talk.dates()
    talk.distressed = True
    assert talk.dates() == "" and Talk("en", priya, True).dates() == ""


def test_the_dates_reach_the_reply_model():
    class Records(Model):
        def chat(self, messages):
            self.system = messages[0]["content"]
            return "It was due earlier this month."

    priya = next(b for b in profiles.BORROWERS if b.borrower_id == "priya")
    model, talk = Records("Sarvam", ""), Talk("en", priya, False)
    Ava(model).words(talk, "ask_date", "calm", "continue", None)
    assert talk.dates() in model.system


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_the_extension_line_says_the_asked_date_again_and_the_latest_date(lang):
    priya = next(b for b in profiles.BORROWERS if b.borrower_id == "priya")
    talk = Talk(lang, priya, False)
    words, _ = Ava(Model("Sarvam", "x")).words(talk, "lastdate", "calm", "continue", None, talk.latest)
    assert closing.spoken_date(talk.asked, lang) in words and closing.spoken_date(talk.latest, lang) in words


@pytest.mark.parametrize("lang", ["en", "hi"])
@pytest.mark.parametrize("name", ["open", "ask_date"])
def test_ava_asks_for_a_date_not_a_weekday(lang, name):
    words = Ava(Model("Sarvam", "x")).fixed(Talk(lang, None, False), name)
    assert closing.asked_by(date.today(), lang) in words and "{" not in words
    assert "Friday" not in words and "शुक्रवार" not in words


@pytest.mark.parametrize("state, moves", [("angry", True), ("calm", True), ("distressed", False), ("stressed", True),
                                          ("resigned", True)])
def test_an_agreement_of_their_own_moves_the_call_on_unless_they_are_distressed(state, moves):
    today, day = date(2026, 12, 15), date(2026, 12, 18)
    ask = dict(state=state, offered=False, today=today, latest=date(2026, 12, 25), action="slow down and empathise")
    first = closing.decide("date", day, asked=None, last="empathise", **ask)
    assert (first is not None and first[0] == "readback") is moves
    if moves:
        assert closing.decide("yes", asked=day, last="readback", **ask)[:2] == ("confirm", day)


def test_an_angry_borrower_asking_for_time_or_refusing_is_still_not_pushed():
    for label in ("later", "no"):
        assert closing.decide(label, state="angry", asked=None, offered=True, today=date(2026, 12, 15),
                              latest=date(2026, 12, 25)) is None


@pytest.mark.parametrize("before", ["empathise", "thank", "open"])
def test_saying_they_will_pay_goes_to_the_confirm_question_then_notes_it(before):
    talk = Talk("hi", None, False)
    talk.said(before, "...")
    ava = Ava(Model("Sarvam", "will_pay"))
    move, day, _, _ = ava.choose(talk, "ठीक है, मैं भर दूंगा।", "resigned", "continue")
    assert (move, day) == ("readback", closing.proposed("open", date.today(), None))
    talk.said(move, "...", day)
    assert ava.choose(talk, "हाँ, भर दूंगा।", "calm", "continue")[:2] == ("confirm", day)


def test_a_resigned_promise_is_marked_and_a_calm_one_is_not():
    assert credibility.possibly_resigned({"calm": 8, "resigned": 3})
    assert credibility.possibly_resigned({"calm": 8}, low_yes=True)
    assert not credibility.possibly_resigned({"calm": 8, "resigned": 2})


def refuse(state, times, allowed=("warn about consequences",), before="empathise", said="wont_pay"):
    """The lines Ava answers that many refusals with."""
    talk, ava, lines = Talk("en", None, False), Ava(Model("Sarvam", said)), []
    talk.said(before, "...")
    for _ in range(times):
        move, day, _, _ = ava.choose(talk, "I will not pay.", state, "continue", list(allowed))
        lines.append(move)
        talk.said(move, "...", day)
    return lines


def test_a_refusal_gets_a_plan_then_the_consequences_if_calm_then_the_last_question():
    assert refuse("calm", 3) == ["restructure", "warn", "final"]


def test_an_angry_voice_or_a_shut_latch_never_hears_of_consequences():
    assert refuse("angry", 3) == ["restructure", "empathise", "bye"]
    assert refuse("calm", 3, allowed=()) == ["restructure", "restructure", "final"]
    assert "warn" not in refuse("distressed", 3) + refuse("resigned", 3)
