import http.client
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


MCP_PROTOCOL_VERSION = "2025-03-26"


# Since 2026-11-26 the router knows its caller as a project: one token, a list
# of granted models and, later, a monthly limit (model-router-mcp ADR-0011).
# These answers are about the project, not about an outage, and the operator
# pressing «Перевести» has to read them as such. The texts are Russian because
# the job's error line is shown on the news page as it is.
ROUTER_ANSWERS = {
    "unauthenticated": "токен проекта не принят: его нет, он неверный или отозван",
    "project_suspended": "проект приостановлен, закрыт или его срок истёк",
    "operator_only": "вызов закрыт для проектов, это ошибка в коде сборщика",
    "model_not_allowed": "модель перевода не выдана проекту",
    "outside_perimeter": "проекту разрешены только внутренние провайдеры, а запрошен внешний",
    "limit_exceeded": "месячный лимит проекта израсходован",
    "provider_busy": "общий сервер моделей занят, повторите через минуту",
}

# MCP tools carry the envelope's facts in the error text: «… [code=… log_id=…]».
_ROUTER_FACTS = re.compile(r"\[code=([a-z_]+)(?: [^\]]*)?\]")


class ModelRouterError(RuntimeError):
    """A failed router call. `code` is the router's own error code when it named one."""

    def __init__(self, message: str, code: str = "") -> None:
        super().__init__(message)
        self.code = code


def _named(code: str, detail: str) -> ModelRouterError | None:
    """The error for an answer the router explained with a known code, else None."""
    if code not in ROUTER_ANSWERS:
        return None
    text = f"Роутер моделей отказал ({code}): {ROUTER_ANSWERS[code]}"
    detail = " ".join(detail.split())[:300]
    if detail:
        text += f". Ответ роутера: {detail}"
    return ModelRouterError(text, code)


def _tool_failure(prefix: str, text: str) -> ModelRouterError:
    found = _ROUTER_FACTS.search(text)
    return (found and _named(found.group(1), text)) or ModelRouterError(f"{prefix}: {text}")


def _http_failure(exc: urllib.error.HTTPError) -> ModelRouterError:
    """An HTTP error answer, read as the router's envelope `{"error": {code, message}}`."""
    code, message = "", ""
    try:
        error = json.loads(exc.read().decode("utf-8", "replace")).get("error")
    except (OSError, ValueError, AttributeError):
        error = None
    if isinstance(error, dict):
        code = str(error.get("code") or "")
        message = str(error.get("message") or "")
    if not code and exc.code == 401:  # a 401 with no envelope is still a rejected credential
        code = "unauthenticated"
    return _named(code, message) or ModelRouterError(f"model router returned HTTP {exc.code}", code)


def _post(url: str, token: str, payload: dict[str, Any], timeout: float) -> tuple[str, str]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    for _ in range(3):
        request = urllib.request.Request(url, data=body, method="POST")
        request.add_header("Content-Type", "application/json")
        request.add_header("Accept", "application/json, text/event-stream")
        request.add_header("MCP-Protocol-Version", MCP_PROTOCOL_VERSION)
        if token:
            request.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read().decode("utf-8"), response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as exc:
            if exc.code in (307, 308) and exc.headers.get("Location"):
                url = urllib.parse.urljoin(url, exc.headers["Location"])
                continue
            raise _http_failure(exc) from exc
        except (http.client.HTTPException, OSError) as exc:
            # OSError covers URLError, a timeout and a reset; HTTPException is an
            # answer cut short (IncompleteRead), which urlopen does not wrap.
            reason = getattr(exc, "reason", None) or f"{type(exc).__name__}: {exc}"
            raise ModelRouterError(f"model router is unavailable: {reason}") from exc
    raise ModelRouterError("model router returned too many redirects")


def _rpc_response(raw: str, content_type: str, request_id: int) -> dict[str, Any]:
    messages: list[dict[str, Any]] = []
    if content_type.startswith("text/event-stream"):
        for line in raw.splitlines():
            if line.startswith("data:") and line[5:].strip():
                try:
                    messages.append(json.loads(line[5:].strip()))
                except json.JSONDecodeError as exc:
                    raise ModelRouterError("model router returned invalid event data") from exc
    elif raw.strip():
        try:
            messages.append(json.loads(raw))
        except json.JSONDecodeError as exc:
            raise ModelRouterError("model router returned invalid JSON") from exc
    for message in messages:
        if message.get("id") == request_id and ("result" in message or "error" in message):
            return message
    raise ModelRouterError("model router response did not contain the requested result")


def call_chat(
    *,
    url: str,
    token: str,
    messages: list[dict[str, str]],
    external_user_id: str,
    provider: str = "",
    model_id: str = "",
    tier: str = "",
    params: dict[str, Any] | None = None,
    timeout: float = 300.0,
) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "external_user_id": external_user_id,
        "messages": messages,
        "params": params or {},
    }
    if provider:
        arguments["provider"] = provider
    if model_id:
        arguments["model_id"] = model_id
    if tier:
        arguments["tier"] = tier
    request_id = 1
    payload = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": "chat", "arguments": arguments},
    }
    raw, content_type = _post(url, token, payload, timeout)
    response = _rpc_response(raw, content_type, request_id)
    if "error" in response:
        error = response["error"]
        raise _tool_failure("model router error", str(error.get("message", error)))
    result = response["result"]
    if not isinstance(result, dict):
        raise ModelRouterError("model router returned an unexpected tool response")
    if result.get("isError"):
        texts = [part.get("text", "") for part in result.get("content", []) if part.get("type") == "text"]
        raise _tool_failure("model call failed", " ".join(texts) or str(result))
    reply = result.get("structuredContent")
    if isinstance(reply, dict) and set(reply) == {"result"}:
        reply = reply["result"]
    if reply is None:
        texts = [part.get("text", "") for part in result.get("content", []) if part.get("type") == "text"]
        reply = {"text": "\n".join(texts)}
    if not isinstance(reply, dict) or not isinstance(reply.get("text"), str):
        raise ModelRouterError("model router returned an unexpected chat response")
    return reply
