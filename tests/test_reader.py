"""Checks what we send to the Claude API and how we handle its answers, without calling it."""

import json
from pathlib import Path

import anthropic
import httpx2
import pytest

from engine import reader

KEY = json.loads((Path(__file__).parent / "quotes" / "01-crm.json").read_text())


@pytest.fixture
def api(monkeypatch):
    sent, reply = [], {"stop_reason": "end_turn", "text": json.dumps(KEY["reading"]), "status": 200}
    real = anthropic.Anthropic

    def answer(request):
        sent.append(json.loads(request.content))
        if reply["status"] != 200:
            error = {"type": "invalid_request_error", "message": "private detail"}
            return httpx2.Response(reply["status"], json={"type": "error", "error": error})
        body = {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": reader.MODEL,
            "content": [{"type": "text", "text": reply["text"]}],
            "stop_reason": reply["stop_reason"],
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }
        return httpx2.Response(200, json=body)

    def fake():
        web = httpx2.Client(transport=httpx2.MockTransport(answer))
        return real(api_key="test", http_client=web)

    monkeypatch.setattr(reader.anthropic, "Anthropic", fake)
    return sent, reply


def test_reads_a_quote(api):
    sent, _ = api
    assert reader.read_quote("hello").model_dump() == KEY["reading"]
    assert sent[0]["model"] == reader.MODEL
    assert sent[0]["messages"][0]["content"] == "<quote>\nhello\n</quote>"
    assert sent[0]["output_config"]["format"]["type"] == "json_schema"
    assert sent[0]["output_config"]["effort"] == "medium"


@pytest.mark.parametrize(
    "change",
    [{"stop_reason": "refusal"}, {"stop_reason": "max_tokens", "text": '{"vendor":'}, {"status": 400}],
)
def test_failures_become_a_safe_message(api, change):
    api[1].update(change)
    with pytest.raises(reader.CouldNotRead) as problem:
        reader.read_quote("hello")
    assert "private detail" not in str(problem.value)
