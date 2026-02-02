"""Tests for the OpenAI-compatible chat endpoints.

Tests ``GET /v1/models`` and ``POST /v1/chat/completions`` (both streaming
and non-streaming), including unprefixed routes (``/models``,
``/chat/completions``) for maximum client compatibility.
"""

import pytest
from rpbot.models import (
    ChatCompletionChoice,
    ChatCompletionResponse,
    ChatMessage,
    CompletionUsage,
    ModelCapabilities,
    ModelListResponse,
    ModelObject,
    ModelQuantization,
)


def test_list_models_returns_openai_format(client, mock_llm_client):
    """GET /v1/models should return model list with extended metadata."""
    mock_llm_client.list_models.return_value = ModelListResponse(
        data=[
            ModelObject(
                id="model-a",
                created=1000,
                owned_by="local",
                type="llm",
                architecture="llama",
                quantization=ModelQuantization(name="Q8_0", bits_per_weight=8),
                max_context_length=32768,
                capabilities=ModelCapabilities(vision=False),
            ),
            ModelObject(id="model-b", created=2000, owned_by="local"),
        ]
    )

    response = client.get("/v1/models")

    assert response.status_code == 200
    data = response.json()
    assert data["object"] == "list"
    assert len(data["data"]) == 2
    m0 = data["data"][0]
    assert m0["id"] == "model-a"
    assert m0["object"] == "model"
    assert m0["type"] == "llm"
    assert m0["architecture"] == "llama"
    assert m0["quantization"]["name"] == "Q8_0"
    assert m0["max_context_length"] == 32768
    assert m0["capabilities"]["vision"] is False
    assert data["data"][1]["id"] == "model-b"


def test_chat_completions_returns_openai_format(client, mock_llm_client):
    """POST /v1/chat/completions should return an OpenAI-format response."""
    mock_llm_client.complete.return_value = ChatCompletionResponse(
        id="chatcmpl-test123",
        created=1700000000,
        model="test-model",
        choices=[
            ChatCompletionChoice(
                index=0,
                message=ChatMessage(role="assistant", content="Hello!"),
                finish_reason="stop",
            )
        ],
        usage=CompletionUsage(prompt_tokens=5, completion_tokens=3, total_tokens=8),
    )

    response = client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user", "content": "Hi"}]},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "chatcmpl-test123"
    assert data["object"] == "chat.completion"
    assert data["created"] == 1700000000
    assert data["model"] == "test-model"
    assert len(data["choices"]) == 1
    assert data["choices"][0]["index"] == 0
    assert data["choices"][0]["message"]["role"] == "assistant"
    assert data["choices"][0]["message"]["content"] == "Hello!"
    assert data["choices"][0]["finish_reason"] == "stop"
    assert data["usage"]["total_tokens"] == 8


def test_chat_completions_stream_returns_sse(client, mock_llm_client):
    """POST /v1/chat/completions with stream=true should return OpenAI SSE chunks."""

    async def fake_stream(request):
        yield (
            'data: {"id":"chatcmpl-abc","object":"chat.completion.chunk",'
            '"created":1700000000,"model":"test-model",'
            '"choices":[{"index":0,"delta":{"role":"assistant"},"finish_reason":null}]}\n\n'
        )
        yield (
            'data: {"id":"chatcmpl-abc","object":"chat.completion.chunk",'
            '"created":1700000000,"model":"test-model",'
            '"choices":[{"index":0,"delta":{"content":"Hello"},"finish_reason":null}]}\n\n'
        )
        yield (
            'data: {"id":"chatcmpl-abc","object":"chat.completion.chunk",'
            '"created":1700000000,"model":"test-model",'
            '"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\n'
        )
        yield "data: [DONE]\n\n"

    mock_llm_client.stream.return_value = fake_stream(None)

    response = client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "Hi"}],
            "stream": True,
        },
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    text = response.text
    assert "chat.completion.chunk" in text
    assert '"role":"assistant"' in text or '"role": "assistant"' in text
    assert "Hello" in text
    assert '"finish_reason":"stop"' in text or '"finish_reason": "stop"' in text
    assert "[DONE]" in text


def test_chat_completions_validates_empty_messages(client):
    """POST /v1/chat/completions should reject an empty messages list."""
    response = client.post("/v1/chat/completions", json={"messages": []})
    assert response.status_code == 422


def test_chat_completions_validates_invalid_role(client):
    """POST /v1/chat/completions should reject messages with invalid roles."""
    response = client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "invalid", "content": "Hi"}]},
    )
    assert response.status_code == 422


def test_chat_completions_validates_missing_content(client):
    """POST /v1/chat/completions should reject messages missing content."""
    response = client.post(
        "/v1/chat/completions",
        json={"messages": [{"role": "user"}]},
    )
    assert response.status_code == 422


def test_chat_completions_validates_invalid_character_card(client):
    """POST /v1/chat/completions should return 422 for invalid character_card."""
    response = client.post(
        "/v1/chat/completions",
        json={
            "messages": [{"role": "user", "content": "Hi"}],
            "character_card": {"additionalProp1": {}},
        },
    )
    assert response.status_code == 422
    assert "character_card" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# Unprefixed routes (compatibility with SillyTavern and other clients)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/models", "/v1/models"])
def test_models_accessible_at_both_paths(client, mock_llm_client, path):
    """GET /models and GET /v1/models should both return model list."""
    mock_llm_client.list_models.return_value = ModelListResponse(
        data=[ModelObject(id="test-model")]
    )
    response = client.get(path)
    assert response.status_code == 200
    assert response.json()["data"][0]["id"] == "test-model"


@pytest.mark.parametrize("path", ["/chat/completions", "/v1/chat/completions"])
def test_chat_completions_accessible_at_both_paths(client, mock_llm_client, path):
    """POST /chat/completions and POST /v1/chat/completions should both work."""
    mock_llm_client.complete.return_value = ChatCompletionResponse(
        id="chatcmpl-test",
        created=1700000000,
        model="test-model",
        choices=[
            ChatCompletionChoice(
                index=0,
                message=ChatMessage(role="assistant", content="Hi!"),
                finish_reason="stop",
            )
        ],
    )
    response = client.post(path, json={"messages": [{"role": "user", "content": "Hello"}]})
    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "Hi!"
