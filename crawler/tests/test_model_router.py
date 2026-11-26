"""The router client: a refusal of the project must not read as an outage."""

import http.client
import io
import json
import urllib.error

import pytest

from collector.services import model_router
from collector.services.model_router import ModelRouterError, call_chat


def _call():
    return call_chat(url="http://router/mcp/", token="mrp_x",
                     messages=[{"role": "user", "content": "hi"}], external_user_id="t")


def _http_error(status, body):
    return urllib.error.HTTPError("http://router/mcp/", status, "refused", {}, io.BytesIO(body))


def _envelope(code, message):
    return json.dumps({"error": {"code": code, "message": message}}).encode()


def _raises(monkeypatch, error):
    def urlopen(request, timeout):
        raise error

    monkeypatch.setattr(model_router.urllib.request, "urlopen", urlopen)
    with pytest.raises(ModelRouterError) as caught:
        _call()
    return caught.value


def _tool_reply(monkeypatch, result):
    raw = json.dumps({"jsonrpc": "2.0", "id": 1, "result": result})
    monkeypatch.setattr(model_router, "_post", lambda *args: (raw, "application/json"))


def test_a_rejected_token_is_named_as_such(monkeypatch):
    error = _raises(monkeypatch, _http_error(401, _envelope("unauthenticated", "Нужен токен проекта.")))
    assert error.code == "unauthenticated"
    assert "токен проекта не принят" in str(error)
    assert "Нужен токен проекта." in str(error)


def test_a_bare_401_still_means_the_credential(monkeypatch):
    assert _raises(monkeypatch, _http_error(401, b"nope")).code == "unauthenticated"


def test_an_unexplained_http_error_keeps_its_status(monkeypatch):
    error = _raises(monkeypatch, _http_error(502, b"Bad Gateway"))
    assert str(error) == "model router returned HTTP 502"
    assert error.code == ""


@pytest.mark.parametrize("broken", [
    http.client.IncompleteRead(b"x" * 135),
    ConnectionResetError(104, "reset"),
    TimeoutError("timed out"),
    urllib.error.URLError("refused"),
])
def test_a_broken_connection_is_reported_as_unavailable(monkeypatch, broken):
    error = _raises(monkeypatch, broken)
    assert str(error).startswith("model router is unavailable: ")
    assert error.code == ""


def test_a_model_outside_the_grant_is_read_from_the_tool_text(monkeypatch):
    _tool_reply(monkeypatch, {"isError": True, "content": [{
        "type": "text",
        "text": "Модель deepseek-v4-pro не выдана проекту posinus [code=model_not_allowed log_id=9]",
    }]})
    with pytest.raises(ModelRouterError) as caught:
        _call()
    assert caught.value.code == "model_not_allowed"
    assert "модель перевода не выдана проекту" in str(caught.value)
    assert "log_id=9" in str(caught.value)


def test_a_provider_error_is_left_as_the_router_worded_it(monkeypatch):
    _tool_reply(monkeypatch, {"isError": True, "content": [{
        "type": "text", "text": "upstream 500 [code=provider_error provider_status=500]"}]})
    with pytest.raises(ModelRouterError) as caught:
        _call()
    assert str(caught.value).startswith("model call failed: upstream 500")


def test_the_application_is_not_named_in_the_call(monkeypatch):
    sent = {}

    def post(url, token, payload, timeout):
        sent.update(payload["params"]["arguments"])
        reply = {"jsonrpc": "2.0", "id": 1, "result": {"structuredContent": {"text": "ok"}}}
        return json.dumps(reply), "application/json"

    monkeypatch.setattr(model_router, "_post", post)
    assert _call()["text"] == "ok"
    assert "app_url" not in sent and "app_name" not in sent
