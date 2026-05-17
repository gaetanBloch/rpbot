"""Tests for vision (image input) support.

Covers content_as_text helper, ChatMessage with multimodal content,
prompt pipeline preservation, echo mode, and session handling.
"""

import pytest
from rpbot.config import Settings
from rpbot.models import (
    ChatCompletionChoice,
    ChatCompletionResponse,
    ChatMessage,
    ChatRequest,
    CompletionUsage,
    ContentPartImageUrl,
    ContentPartText,
    ImageUrl,
    content_as_text,
)
from rpbot.prompt import build_prompt
from rpbot.sessions import SessionManager, estimate_tokens

# ── content_as_text helper ────────────────────────────────────────────────────


class TestContentAsText:
    def test_string_passthrough(self):
        assert content_as_text("Hello world") == "Hello world"

    def test_empty_string(self):
        assert content_as_text("") == ""

    def test_content_array_text_only(self):
        parts = [ContentPartText(text="Hello"), ContentPartText(text="world")]
        assert content_as_text(parts) == "Hello world"

    def test_content_array_with_image(self):
        parts = [
            ContentPartText(text="What is this?"),
            ContentPartImageUrl(image_url=ImageUrl(url="data:image/png;base64,x")),
        ]
        assert content_as_text(parts) == "What is this?"

    def test_content_array_image_only(self):
        parts = [
            ContentPartImageUrl(image_url=ImageUrl(url="data:image/png;base64,x")),
        ]
        assert content_as_text(parts) == ""

    def test_empty_array(self):
        assert content_as_text([]) == ""

    def test_mixed_parts_ordering(self):
        parts = [
            ContentPartText(text="First"),
            ContentPartImageUrl(image_url=ImageUrl(url="data:image/png;base64,x")),
            ContentPartText(text="Second"),
        ]
        assert content_as_text(parts) == "First Second"


# ── ChatMessage parsing ──────────────────────────────────────────────────────


class TestChatMessageMultimodal:
    def test_string_content(self):
        msg = ChatMessage(role="user", content="Hello")
        assert msg.content == "Hello"

    def test_content_array(self):
        msg = ChatMessage(
            role="user",
            content=[
                {"type": "text", "text": "What is this?"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
            ],
        )
        assert isinstance(msg.content, list)
        assert len(msg.content) == 2
        assert isinstance(msg.content[0], ContentPartText)
        assert isinstance(msg.content[1], ContentPartImageUrl)
        assert msg.content[0].text == "What is this?"
        assert msg.content[1].image_url.url == "data:image/png;base64,x"

    def test_content_array_with_detail(self):
        msg = ChatMessage(
            role="user",
            content=[
                {
                    "type": "image_url",
                    "image_url": {
                        "url": "data:image/png;base64,x",
                        "detail": "high",
                    },
                },
            ],
        )
        assert msg.content[0].image_url.detail == "high"


# ── ChatRequest serialization ─────────────────────────────────────────────────


class TestChatRequestSerialization:
    def test_preserves_content_array(self):
        req = ChatRequest(
            messages=[
                ChatMessage(
                    role="user",
                    content=[
                        {"type": "text", "text": "Describe this"},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
                    ],
                )
            ]
        )
        dumped = req.model_dump()
        msg_content = dumped["messages"][0]["content"]
        assert isinstance(msg_content, list)
        assert msg_content[0]["type"] == "text"
        assert msg_content[1]["type"] == "image_url"

    def test_string_content_unchanged(self):
        req = ChatRequest(messages=[ChatMessage(role="user", content="Hello")])
        dumped = req.model_dump()
        assert dumped["messages"][0]["content"] == "Hello"


# ── Prompt pipeline with vision ──────────────────────────────────────────────


class TestPromptPipelineVision:
    def test_build_prompt_with_vision_message(self, character_with_lorebook):
        """build_prompt doesn't crash and preserves image parts in output."""
        req = ChatRequest(
            messages=[
                ChatMessage(role="user", content="Tell me about the tower"),
                ChatMessage(
                    role="user",
                    content=[
                        {"type": "text", "text": "What is in this image?"},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
                    ],
                ),
            ]
        )
        result = build_prompt(req, character_with_lorebook, user_name="Tester")
        # Should not crash
        assert len(result.messages) > 0

        # Find the vision message in output — should preserve image part
        vision_msgs = [m for m in result.messages if isinstance(m.content, list)]
        assert len(vision_msgs) == 1
        assert any(isinstance(p, ContentPartImageUrl) for p in vision_msgs[0].content)


# ── Echo mode with vision ────────────────────────────────────────────────────


class TestEchoModeVision:
    @pytest.mark.asyncio
    async def test_echo_mode_extracts_text(self):
        from rpbot.llm import LLMClient

        settings = Settings(echo_mode=True)
        client = LLMClient(settings)
        try:
            req = ChatRequest(
                messages=[
                    ChatMessage(
                        role="user",
                        content=[
                            {"type": "text", "text": "What is this?"},
                            {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
                        ],
                    )
                ]
            )
            response = await client.complete(req)
            assert response.choices[0].message.content == "[Echo] What is this?"
        finally:
            await client.close()


# ── Payload building — vision model detection ────────────────────────────────


class TestBuildPayloadVision:
    """Verify _build_payload flattens content arrays for non-vision models."""

    def test_flattens_content_array_for_non_vision_model(self):
        from rpbot.llm import LLMClient

        settings = Settings()
        client = LLMClient(settings)
        # No vision models cached → all models treated as non-vision
        client._vision_models = set()

        req = ChatRequest(
            model="text-only-model",
            messages=[
                ChatMessage(
                    role="user",
                    content=[
                        {"type": "text", "text": "What is this?"},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}},
                    ],
                )
            ],
        )
        payload = client._build_payload(req)

        # Content should be flattened to a plain string
        assert payload["messages"][0]["content"] == "What is this?"

    def test_preserves_content_array_for_vision_model(self):
        from rpbot.llm import LLMClient

        settings = Settings()
        client = LLMClient(settings)
        client._vision_models = {"vision-model"}

        req = ChatRequest(
            model="vision-model",
            messages=[
                ChatMessage(
                    role="user",
                    content=[
                        {"type": "text", "text": "What is this?"},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}},
                    ],
                )
            ],
        )
        payload = client._build_payload(req)

        # Content should remain as a list for vision-capable models
        assert isinstance(payload["messages"][0]["content"], list)
        assert len(payload["messages"][0]["content"]) == 2
        assert payload["messages"][0]["content"][0]["type"] == "text"
        assert payload["messages"][0]["content"][1]["type"] == "image_url"

    def test_flattens_image_only_to_fallback_text(self):
        from rpbot.llm import LLMClient

        settings = Settings()
        client = LLMClient(settings)
        client._vision_models = set()

        req = ChatRequest(
            model="text-only-model",
            messages=[
                ChatMessage(
                    role="user",
                    content=[
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}},
                    ],
                )
            ],
        )
        payload = client._build_payload(req)

        # Image-only content with no text → fallback string
        assert payload["messages"][0]["content"] == "Describe what you see."

    def test_excludes_none_detail_from_serialized_content(self):
        from rpbot.llm import LLMClient

        settings = Settings()
        client = LLMClient(settings)
        client._vision_models = {"vision-model"}

        req = ChatRequest(
            model="vision-model",
            messages=[
                ChatMessage(
                    role="user",
                    content=[
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,abc"}},
                    ],
                )
            ],
        )
        payload = client._build_payload(req)

        img_part = payload["messages"][0]["content"][0]
        # detail=None should not appear in serialized output
        assert "detail" not in img_part["image_url"]


# ── Session with vision messages ──────────────────────────────────────────────


class TestSessionVision:
    def test_append_exchange_with_vision(self):
        settings = Settings(session_ttl=0)
        manager = SessionManager(settings)

        session = manager.get_or_create(
            character_uuid="test-uuid",
            character_id="test",
            user_name="User",
        )

        user_msg = ChatMessage(
            role="user",
            content=[
                {"type": "text", "text": "Describe this image"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
            ],
        )
        assistant_msg = ChatMessage(role="assistant", content="I see an image.")

        manager.append_exchange(
            session.id,
            [user_msg],
            assistant_msg,
        )

        assert len(session.messages) == 2
        assert isinstance(session.messages[0].content, list)
        assert session.messages[1].content == "I see an image."

    def test_estimate_tokens_with_content_array(self):
        parts = [ContentPartText(text="Hello world, this is a test")]
        tokens = estimate_tokens(parts)
        assert tokens > 0

    def test_edit_message_with_vision(self):
        settings = Settings(session_ttl=0)
        manager = SessionManager(settings)
        session = manager.get_or_create(
            character_uuid="test-uuid",
            character_id="test",
            user_name="User",
        )
        session.messages.append(
            ChatMessage(
                role="user",
                content=[
                    {"type": "text", "text": "Original text"},
                    {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
                ],
            )
        )

        result = manager.edit_message(session.id, 0, "New plain text")
        assert result is not None
        assert result.messages[0].content == "New plain text"


# ── Chat endpoint with vision (mocked LLM) ───────────────────────────────────


class TestChatEndpointVision:
    def test_chat_completions_with_vision(self, client, mock_llm_client):
        mock_llm_client.complete.return_value = ChatCompletionResponse(
            id="chatcmpl-test",
            created=1234567890,
            model="test-model",
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(role="assistant", content="I see a cat."),
                    finish_reason="stop",
                )
            ],
            usage=CompletionUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15),
        )

        response = client.post(
            "/v1/chat/completions",
            json={
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "What is this?"},
                            {"type": "image_url", "image_url": {"url": "data:image/png;base64,x"}},
                        ],
                    }
                ],
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["choices"][0]["message"]["content"] == "I see a cat."
