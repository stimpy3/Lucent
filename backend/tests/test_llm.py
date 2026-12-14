"""What the reply model writes is cleaned before it is spoken."""
import httpx
import pytest

from lucent import llm


@pytest.mark.parametrize("written, spoken", [
    ("Thank you, Mr. [Borrower's Name]. Goodbye.", "Thank you. Goodbye."),
    ("Thank you for calling, Mr./Ms. [Borrower's Name].", "Thank you for calling."),
    ("Thank you, Ms. Smith. That's perfect.", "Thank you. That's perfect."),
    ("Hello Mr. Smith, is Friday fine?", "Hello, is Friday fine?"),
    ("Thank you, [borrower's name]. Friday it is.", "Thank you. Friday it is."),
    ("I am sorry to hear that. Would Friday help?", "I am sorry to hear that. Would Friday help?"),
])
def test_names_and_placeholders_are_never_spoken(monkeypatch, written, spoken):
    answer = httpx.Response(200, json={"message": {"content": written}}, request=httpx.Request("POST", llm.URL))
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: answer)
    assert llm.reply([{"role": "user", "content": "hello"}]) == spoken
