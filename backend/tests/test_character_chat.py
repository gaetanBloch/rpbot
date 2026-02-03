"""Tests for the UUID-based character chat endpoint."""

import base64
import json
import struct
import zlib

import pytest
from rpbot.characters import CharacterStore
from rpbot.config import Settings
from rpbot.models import ChatCompletionResponse

# ---------------------------------------------------------------------------
# Helpers — PNG construction (same as test_characters.py)
# ---------------------------------------------------------------------------

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _make_png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _make_ihdr() -> bytes:
    data = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return _make_png_chunk(b"IHDR", data)


def _make_text_chunk(keyword: str, text: str) -> bytes:
    data = keyword.encode("latin-1") + b"\x00" + text.encode("latin-1")
    return _make_png_chunk(b"tEXt", data)


def _make_iend() -> bytes:
    return _make_png_chunk(b"IEND", b"")


def _make_character_png(card_dict: dict, chunk_keyword: str = "chara") -> bytes:
    card_json = json.dumps(card_dict).encode("utf-8")
    card_b64 = base64.b64encode(card_json).decode("ascii")
    return _PNG_SIGNATURE + _make_ihdr() + _make_text_chunk(chunk_keyword, card_b64) + _make_iend()


SAMPLE_CARD_V2 = {
    "spec": "chara_card_v2",
    "spec_version": "2.0",
    "data": {
        "name": "Luna",
        "description": "An elven seer.",
        "personality": "Wise and cryptic.",
        "scenario": "Under the moonlit canopy.",
        "first_mes": "Welcome, traveler.",
        "mes_example": "",
        "creator_notes": "",
        "system_prompt": "",
        "post_history_instructions": "",
        "alternate_greetings": [],
        "tags": ["fantasy", "elf"],
        "creator": "test-user",
        "character_version": "1.0",
        "extensions": {},
    },
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def char_dir(tmp_path):
    """Create a temp characters directory with a sample PNG character."""
    chars = tmp_path / "characters"
    chars.mkdir()
    png = _make_character_png(SAMPLE_CARD_V2)
    (chars / "luna.png").write_bytes(png)
    return chars


@pytest.fixture
def store(char_dir):
    """Create a CharacterStore pointing at the temp directory."""
    settings = Settings(characters_dir=str(char_dir))
    return CharacterStore(settings)


@pytest.fixture
def luna_uuid(store):
    """Get Luna's deterministic UUID from the store."""
    return store.get_uuid("luna")


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestCharacterChatEndpoint:
    """Tests for POST /v1/characters/{uuid}/chat/completions."""

    def _mock_complete_response(self):
        return ChatCompletionResponse(
            id="chatcmpl-test",
            created=1700000000,
            model="test-model",
            choices=[
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Greetings, traveler."},
                    "finish_reason": "stop",
                }
            ],
        )

    def test_chat_with_valid_uuid(self, client, app, mock_llm_client, char_dir, store, luna_uuid):
        """POST with a valid character UUID should return 200 and apply prompt pipeline."""
        app.state.character_store = store
        mock_llm_client.complete.return_value = self._mock_complete_response()

        response = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={"messages": [{"role": "user", "content": "Hello Luna!"}]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["choices"][0]["message"]["content"] == "Greetings, traveler."

        # Verify the prompt pipeline was applied (system prompt injected)
        mock_llm_client.complete.assert_called_once()
        call_args = mock_llm_client.complete.call_args[0][0]
        assert len(call_args.messages) > 1  # Original + injected context

    def test_chat_with_unknown_uuid(self, client, app, char_dir, store):
        """POST with an unknown UUID should return 404."""
        app.state.character_store = store

        response = client.post(
            "/v1/characters/00000000-0000-0000-0000-000000000000/chat/completions",
            json={"messages": [{"role": "user", "content": "Hello"}]},
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_chat_streaming_with_uuid(
        self, client, app, mock_llm_client, char_dir, store, luna_uuid
    ):
        """POST with stream=true should return a streaming response."""
        app.state.character_store = store

        async def fake_stream(req):
            chunk = (
                'data: {"id":"c","object":"chat.completion.chunk",'
                '"created":0,"model":"m","choices":[{"index":0,'
                '"delta":{"content":"Hi"},"finish_reason":null}]}\n\n'
            )
            yield chunk
            yield "data: [DONE]\n\n"

        mock_llm_client.stream.return_value = fake_stream(None)

        response = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "stream": True,
            },
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")

    def test_body_character_id_ignored(
        self, client, app, mock_llm_client, char_dir, store, luna_uuid
    ):
        """Body-level character_id should be ignored."""
        app.state.character_store = store
        mock_llm_client.complete.return_value = self._mock_complete_response()

        response = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "character_id": "nonexistent",  # Should be ignored
            },
        )

        # Should succeed because the path UUID resolves, body character_id is ignored
        assert response.status_code == 200

    def test_body_character_card_ignored(
        self, client, app, mock_llm_client, char_dir, store, luna_uuid
    ):
        """Body-level character_card should be ignored."""
        app.state.character_store = store
        mock_llm_client.complete.return_value = self._mock_complete_response()

        response = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "character_card": {"spec": "chara_card_v2", "spec_version": "2.0", "data": {}},
            },
        )

        # Should succeed — path UUID is used, body character_card is ignored
        assert response.status_code == 200
