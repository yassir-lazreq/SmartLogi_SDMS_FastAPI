"""Tests for chatbot provider requests without network access."""

from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide a test client for chatbot API requests."""
    with TestClient(app) as test_client:
        yield test_client


def _mock_provider_responses(
    monkeypatch: pytest.MonkeyPatch, responses: list[httpx.Response]
) -> list[httpx.Request]:
    """Route async provider requests to a queue of mocked HTTP responses."""
    requests: list[httpx.Request] = []
    async_client = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if not responses:
            raise AssertionError("Unexpected additional provider request")
        return responses.pop(0)

    def make_client(*, timeout: float) -> httpx.AsyncClient:
        return async_client(transport=httpx.MockTransport(handler), timeout=timeout)

    monkeypatch.setattr("app.modules.chatbot.client.httpx.AsyncClient", make_client)
    return requests


def _completion(reply: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={"choices": [{"message": {"content": reply}}]},
    )


def test_chatbot_returns_primary_provider_reply(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests = _mock_provider_responses(monkeypatch, [_completion("Votre colis est en route.")])

    response = client.post(
        "/chatbot/chat",
        headers={"X-Role": "client"},
        json={
            "message": "Où est mon colis ?",
            "history": [{"role": "assistant", "content": "Bonjour."}],
        },
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "Votre colis est en route."}
    assert len(requests) == 1
    assert requests[0].url.path.endswith("/chat/completions")
    assert requests[0].headers["authorization"].startswith("Bearer ")
    assert b'"role":"system"' in requests[0].content
    assert b'"content":"Bonjour."' in requests[0].content


def test_chatbot_uses_fallback_after_primary_server_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests = _mock_provider_responses(
        monkeypatch,
        [httpx.Response(503), _completion("Consultez votre numéro de suivi.")],
    )

    response = client.post(
        "/chatbot/chat",
        headers={"X-Role": "recipient"},
        json={"message": "Comment suivre mon colis ?"},
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "Consultez votre numéro de suivi."}
    assert len(requests) == 2
    assert requests[0].url.host == "openrouter.ai"
    assert requests[1].url.host == "generativelanguage.googleapis.com"
    assert all(request.url.path.endswith("/chat/completions") for request in requests)


def test_chatbot_returns_llm_error_when_both_providers_fail(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests = _mock_provider_responses(
        monkeypatch,
        [httpx.Response(503), httpx.Response(500)],
    )

    response = client.post(
        "/chatbot/chat",
        headers={"X-Role": "client"},
        json={"message": "Pouvez-vous m'aider ?"},
    )

    assert response.status_code == 502
    assert response.json()["code"] == "LLM_ERROR"
    assert len(requests) == 2
