"""Tests for the LLM client layer."""

import json

import httpx
import pytest
from rpbot.config import Settings
from rpbot.llm import LLMClient
from rpbot.models import ChatMessage, ChatRequest


@pytest.fixture
def settings():
    return Settings()


@pytest.fixture
def chat_request():
    return ChatRequest(
        messages=[ChatMessage(role="user", content="Hello")],
    )


@pytest.fixture
def stream_request():
    return ChatRequest(
        messages=[ChatMessage(role="user", content="Hello")],
        stream=True,
    )


def _make_client(settings, transport):
    """Create an LLMClient with a mock transport."""
    client = LLMClient(settings)
    client._client = httpx.AsyncClient(transport=transport, base_url=settings.llm_base_url)
    return client


class TestComplete:
    """Tests for LLMClient.complete()."""

    async def test_parses_response(self, settings, chat_request):
        """complete() should return a normalized ChatCompletionResponse."""
        mock_response = {
            "id": "chatcmpl-123",
            "object": "chat.completion",
            "created": 1700000000,
            "model": "test-model",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Hi there!"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 5,
                "completion_tokens": 3,
                "total_tokens": 8,
            },
        }

        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=mock_response))
        client = _make_client(settings, transport)

        result = await client.complete(chat_request)

        assert result.id == "chatcmpl-123"
        assert result.object == "chat.completion"
        assert result.created == 1700000000
        assert result.model == "test-model"
        assert len(result.choices) == 1
        assert result.choices[0].index == 0
        assert result.choices[0].message.role == "assistant"
        assert result.choices[0].message.content == "Hi there!"
        assert result.choices[0].finish_reason == "stop"
        assert result.usage is not None
        assert result.usage.total_tokens == 8

        await client.close()

    async def test_fills_defaults_for_missing_fields(self, settings, chat_request):
        """complete() should generate id and created when upstream omits them."""
        mock_response = {
            "model": "test-model",
            "choices": [
                {
                    "message": {"role": "assistant", "content": "Hi!"},
                    "finish_reason": "stop",
                }
            ],
        }

        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=mock_response))
        client = _make_client(settings, transport)

        result = await client.complete(chat_request)

        assert result.id.startswith("chatcmpl-")
        assert result.created > 0
        assert result.object == "chat.completion"
        assert result.choices[0].message.content == "Hi!"
        assert result.usage is None

        await client.close()

    async def test_parses_response_without_usage(self, settings, chat_request):
        """complete() should handle responses missing the usage field."""
        mock_response = {
            "id": "chatcmpl-123",
            "model": "test-model",
            "choices": [
                {
                    "message": {"role": "assistant", "content": "Hi!"},
                    "finish_reason": "stop",
                }
            ],
        }

        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=mock_response))
        client = _make_client(settings, transport)

        result = await client.complete(chat_request)

        assert result.choices[0].message.content == "Hi!"
        assert result.usage is None

        await client.close()

    async def test_connection_error_raises_502(self, settings, chat_request):
        """complete() should raise 502 when the LLM server is unreachable."""

        def raise_connect_error(request):
            raise httpx.ConnectError("Connection refused")

        transport = httpx.MockTransport(raise_connect_error)
        client = _make_client(settings, transport)

        with pytest.raises(Exception) as exc_info:
            await client.complete(chat_request)

        assert exc_info.value.status_code == 502
        assert "Cannot connect" in exc_info.value.detail

        await client.close()

    async def test_timeout_raises_504(self, settings, chat_request):
        """complete() should raise 504 when the LLM server times out."""

        def raise_timeout(request):
            raise httpx.TimeoutException("Timed out")

        transport = httpx.MockTransport(raise_timeout)
        client = _make_client(settings, transport)

        with pytest.raises(Exception) as exc_info:
            await client.complete(chat_request)

        assert exc_info.value.status_code == 504
        assert "timed out" in exc_info.value.detail

        await client.close()

    async def test_forwards_optional_params(self, settings):
        """complete() should include optional params in the payload when set."""
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hello")],
            top_p=0.9,
            frequency_penalty=0.5,
            presence_penalty=0.3,
            stop=["\n"],
            n=2,
        )
        captured_payload = {}

        def capture_request(req):
            captured_payload.update(json.loads(req.content))
            return httpx.Response(
                200,
                json={
                    "id": "chatcmpl-123",
                    "model": "test-model",
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": "Hi"},
                            "finish_reason": "stop",
                        }
                    ],
                },
            )

        transport = httpx.MockTransport(capture_request)
        client = _make_client(settings, transport)

        await client.complete(request)

        assert captured_payload["top_p"] == 0.9
        assert captured_payload["frequency_penalty"] == 0.5
        assert captured_payload["presence_penalty"] == 0.3
        assert captured_payload["stop"] == ["\n"]
        assert captured_payload["n"] == 2

        await client.close()

    async def test_forwards_extended_sampling_params(self, settings):
        """complete() should include extended sampling params in the payload when set."""
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hello")],
            top_k=40,
            min_p=0.05,
            repeat_penalty=1.1,
            seed=42,
            logit_bias={"123": -100.0},
        )
        captured_payload = {}

        def capture_request(req):
            captured_payload.update(json.loads(req.content))
            return httpx.Response(
                200,
                json={
                    "id": "chatcmpl-123",
                    "model": "test-model",
                    "choices": [
                        {
                            "message": {"role": "assistant", "content": "Hi"},
                            "finish_reason": "stop",
                        }
                    ],
                },
            )

        transport = httpx.MockTransport(capture_request)
        client = _make_client(settings, transport)

        await client.complete(request)

        assert captured_payload["top_k"] == 40
        assert captured_payload["min_p"] == 0.05
        assert captured_payload["repeat_penalty"] == 1.1
        assert captured_payload["seed"] == 42
        assert captured_payload["logit_bias"] == {"123": -100.0}

        await client.close()


class TestListModels:
    """Tests for LLMClient.list_models()."""

    async def test_returns_model_list_response(self, settings):
        """list_models() should return a ModelListResponse with normalized entries."""
        mock_response = {
            "data": [
                {
                    "id": "model-alpha",
                    "object": "model",
                    "created": 1000,
                    "owned_by": "test",
                },
                {"id": "model-beta", "object": "model"},
            ]
        }
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=mock_response))
        client = _make_client(settings, transport)

        result = await client.list_models()

        assert result.object == "list"
        assert len(result.data) == 2
        assert result.data[0].id == "model-alpha"
        assert result.data[0].created == 1000
        assert result.data[0].owned_by == "test"
        assert result.data[1].id == "model-beta"
        assert result.data[1].created == 0  # default
        assert result.data[1].owned_by == "local"  # default
        await client.close()

    async def test_preserves_rich_metadata(self, settings):
        """list_models() should pass through extended model metadata."""
        mock_response = {
            "data": [
                {
                    "id": "dolphin-mistral-24b",
                    "object": "model",
                    "type": "llm",
                    "publisher": "blinkdotwav",
                    "key": "dolphin-mistral-24b",
                    "display_name": "Dolphin Mistral 24B",
                    "architecture": "llama",
                    "quantization": {
                        "name": "Q8_0",
                        "bits_per_weight": 8,
                    },
                    "size_bytes": 25054780480,
                    "params_string": "24B",
                    "loaded_instances": [
                        {
                            "id": "dolphin-mistral-24b",
                            "config": {
                                "context_length": 32768,
                                "eval_batch_size": 512,
                                "flash_attention": True,
                                "offload_kv_cache_to_gpu": True,
                            },
                        }
                    ],
                    "max_context_length": 32768,
                    "format": "gguf",
                    "capabilities": {
                        "vision": False,
                        "trained_for_tool_use": False,
                    },
                    "description": None,
                }
            ]
        }
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=mock_response))
        client = _make_client(settings, transport)

        result = await client.list_models()

        m = result.data[0]
        assert m.id == "dolphin-mistral-24b"
        assert m.type == "llm"
        assert m.publisher == "blinkdotwav"
        assert m.architecture == "llama"
        assert m.quantization is not None
        assert m.quantization.name == "Q8_0"
        assert m.quantization.bits_per_weight == 8
        assert m.size_bytes == 25054780480
        assert m.params_string == "24B"
        assert m.max_context_length == 32768
        assert m.format == "gguf"
        assert m.capabilities is not None
        assert m.capabilities.vision is False
        assert len(m.loaded_instances) == 1
        assert m.loaded_instances[0].config.context_length == 32768
        assert m.loaded_instances[0].config.flash_attention is True
        await client.close()

    async def test_parses_rich_models_key_response(self, settings):
        """list_models() should handle LM Studio /api/v1/models 'models' key with 'key' as id."""
        mock_response = {
            "models": [
                {
                    "type": "llm",
                    "key": "dolphin-mistral-24b@q8_0",
                    "publisher": "bartowski",
                    "display_name": "Dolphin Mistral 24B",
                    "architecture": "llama",
                    "quantization": {"name": "Q8_0", "bits_per_weight": 8},
                    "max_context_length": 32768,
                },
                {
                    "type": "llm",
                    "key": "mythomax-l2-13b",
                    "publisher": "test",
                },
            ]
        }
        transport = httpx.MockTransport(lambda request: httpx.Response(200, json=mock_response))
        client = _make_client(settings, transport)

        result = await client.list_models()

        assert len(result.data) == 2
        assert result.data[0].id == "dolphin-mistral-24b@q8_0"
        assert result.data[0].architecture == "llama"
        assert result.data[0].quantization.name == "Q8_0"
        assert result.data[0].max_context_length == 32768
        assert result.data[1].id == "mythomax-l2-13b"
        await client.close()

    async def test_falls_back_to_v1_models(self, settings):
        """list_models() should fall back to /v1/models when /api/v1 is 404."""
        v1_response = {
            "data": [
                {"id": "fallback-model", "object": "model"},
            ]
        }

        def route_handler(request):
            if "/api/v1/" in str(request.url):
                return httpx.Response(404)
            return httpx.Response(200, json=v1_response)

        transport = httpx.MockTransport(route_handler)
        client = _make_client(settings, transport)

        result = await client.list_models()

        assert len(result.data) == 1
        assert result.data[0].id == "fallback-model"
        await client.close()

    async def test_connection_error_raises_502(self, settings):
        """list_models() should raise 502 when the LLM server is unreachable."""

        def raise_connect_error(request):
            raise httpx.ConnectError("Connection refused")

        transport = httpx.MockTransport(raise_connect_error)
        client = _make_client(settings, transport)

        with pytest.raises(Exception) as exc_info:
            await client.list_models()

        assert exc_info.value.status_code == 502
        await client.close()


class TestStream:
    """Tests for LLMClient.stream()."""

    async def test_yields_normalized_chunks(self, settings, stream_request):
        """stream() should yield normalized OpenAI SSE chunks."""

        def _chunk(delta, finish=None):
            c = {"delta": delta, "index": 0}
            if finish:
                c["finish_reason"] = finish
            obj = {"id": "chatcmpl-up", "choices": [c], "model": "t"}
            return f"data: {json.dumps(obj)}\n\n"

        sse_body = (
            _chunk({"role": "assistant"})
            + _chunk({"content": "Hello"})
            + _chunk({"content": " world"})
            + _chunk({}, finish="stop")
            + "data: [DONE]\n\n"
        )

        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                200,
                content=sse_body.encode(),
                headers={"content-type": "text/event-stream"},
            )
        )
        client = _make_client(settings, transport)

        chunks = []
        async for chunk in client.stream(stream_request):
            chunks.append(chunk)

        await client.close()

        # 4 normalized chunks + [DONE]
        assert len(chunks) == 5

        # First chunk: role-only
        c0 = json.loads(chunks[0].removeprefix("data: ").strip())
        assert c0["object"] == "chat.completion.chunk"
        assert c0["choices"][0]["delta"]["role"] == "assistant"

        # All chunks share a single consistent RPBot-generated ID
        # (NOT the upstream "chatcmpl-up" — RPBot generates its own)
        rpbot_id = c0["id"]
        assert rpbot_id.startswith("chatcmpl-")
        assert rpbot_id != "chatcmpl-up"

        # Content chunks
        c1 = json.loads(chunks[1].removeprefix("data: ").strip())
        assert c1["choices"][0]["delta"]["content"] == "Hello"
        assert c1["id"] == rpbot_id

        c2 = json.loads(chunks[2].removeprefix("data: ").strip())
        assert c2["choices"][0]["delta"]["content"] == " world"
        assert c2["id"] == rpbot_id

        # Finish chunk
        c3 = json.loads(chunks[3].removeprefix("data: ").strip())
        assert c3["choices"][0]["finish_reason"] == "stop"
        assert c3["id"] == rpbot_id

        # Done
        assert "[DONE]" in chunks[4]
