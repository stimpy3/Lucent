"""The language model only words the move the rules chose (lucent/agent.py)."""
import pytest

from lucent import agent
from lucent.dialog import LINES


class Model:
    def __init__(self, answer):
        self.answer, self.sent = answer, None

    def chat(self, messages):
        self.sent = messages
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def word(llm, line="empathise_en", history=()):
    return agent.word(llm, line, "en", "angry", "slow down and empathise", list(history))


def test_the_model_is_told_the_move_the_state_and_the_conversation():
    llm = Model("I understand. What happened?")
    assert word(llm, history=[("ava", "Hello."), ("borrower", "I lost my job.")]) == (llm.answer, "model")
    system = llm.sent[0]["content"]
    assert "angry" in system and "slow down and empathise" in system and agent.TASKS["empathise"] in system
    assert [m["role"] for m in llm.sent[1:]] == ["assistant", "user"]


@pytest.mark.parametrize("line", ["open_en", "handoff_hi"])
def test_the_consent_notice_and_the_handoff_are_never_reworded(line):
    llm = Model("something else")
    assert word(llm, line) == (LINES[line]["text"].replace("{amount}", "five thousand"), "fixed line") and llm.sent is None


@pytest.mark.parametrize("answer", ["Please pay today.", "We may take legal action.", "आज ही पैसे दीजिए।", "",
                                    "x" * 400, TimeoutError()])
def test_pressure_or_a_failure_falls_back_to_the_fixed_line(answer):
    assert word(Model(answer))[0] == LINES["empathise_en"]["text"]


def test_today_is_said_only_on_the_push_move():
    llm = Model("Can you make the payment today?")
    assert word(llm, "push_en")[1] == "model"
    assert word(llm, "ask_date_en")[0] == LINES["ask_date_en"]["text"].replace("{amount}", "five thousand")


@pytest.mark.parametrize("answer, label", [("off_topic", "off_topic"), (" Question_Amount.", "question_amount"),
                                           ("I think so", None), (TimeoutError(), None)])
def test_judge_gives_a_label_or_nothing(answer, label):
    assert agent.judge(Model(answer), "Will it be paid by Friday?", "hmm") == label


def test_judge_asks_nothing_without_a_question_or_words():
    llm = Model("yes")
    assert agent.judge(llm, None, "yes") is None and agent.judge(llm, "Paid?", "") is None and llm.sent is None


def test_groq_hands_the_reply_to_the_fallback_on_any_error(monkeypatch):
    from lucent import groq

    def refuse(*args, **kwargs):
        raise OSError("429 Too Many Requests")

    class Backup:
        def chat(self, messages):
            return "yes"

    monkeypatch.setattr(groq.urllib.request, "urlopen", refuse)
    assert groq.Groq("key", fallback=Backup()).chat([]) == "yes"
    assert agent.judge(groq.Groq("key"), "Will you pay?", "ok") is None
