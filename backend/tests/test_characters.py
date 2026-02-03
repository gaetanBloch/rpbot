"""Tests for the character store and character API endpoints."""

import base64
import json
import struct
import zlib

import pytest
from rpbot.characters import CharacterStore
from rpbot.config import Settings

# ---------------------------------------------------------------------------
# Helpers — reuse the PNG construction from test_cardparser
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

SAMPLE_CARD_V2_B = {
    "spec": "chara_card_v2",
    "spec_version": "2.0",
    "data": {
        **SAMPLE_CARD_V2["data"],
        "name": "Kael",
        "description": "A dark knight.",
        "tags": ["dark", "knight"],
        "creator": "another-user",
    },
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def char_dir(tmp_path):
    """Create a temp characters directory with sample files."""
    chars = tmp_path / "characters"
    chars.mkdir()

    # PNG character
    png = _make_character_png(SAMPLE_CARD_V2)
    (chars / "luna.png").write_bytes(png)

    # JSON character
    (chars / "kael.json").write_text(json.dumps(SAMPLE_CARD_V2_B), encoding="utf-8")

    return chars


@pytest.fixture
def store(char_dir):
    """Create a CharacterStore pointing at the temp directory."""
    settings = Settings(characters_dir=str(char_dir))
    return CharacterStore(settings)


# ---------------------------------------------------------------------------
# Tests — CharacterStore
# ---------------------------------------------------------------------------


class TestCharacterStore:
    """Tests for CharacterStore."""

    def test_lists_characters(self, store):
        """list_characters() should return summaries for all characters."""
        result = store.list_characters()

        assert len(result) == 2
        names = {c.name for c in result}
        assert "Luna" in names
        assert "Kael" in names

    def test_list_includes_metadata(self, store):
        """list_characters() should include tags, creator, and format."""
        result = store.list_characters()
        by_name = {c.name: c for c in result}

        luna = by_name["Luna"]
        assert luna.id == "luna"
        assert luna.file_format == "png"
        assert luna.tags == ["fantasy", "elf"]
        assert luna.creator == "test-user"

        kael = by_name["Kael"]
        assert kael.id == "kael"
        assert kael.file_format == "json"

    def test_get_character_png(self, store):
        """get_character() should load a PNG character card."""
        result = store.get_character("luna")

        assert result.id == "luna"
        assert result.file_format == "png"
        assert result.spec == "chara_card_v2"
        assert result.data["name"] == "Luna"

    def test_get_character_json(self, store):
        """get_character() should load a JSON character card."""
        result = store.get_character("kael")

        assert result.id == "kael"
        assert result.file_format == "json"
        assert result.data["name"] == "Kael"

    def test_get_card_returns_character_card(self, store):
        """get_card() should return a CharacterCard model."""
        card = store.get_card("luna")

        assert card.spec == "chara_card_v2"
        assert card.data.name == "Luna"

    def test_get_missing_character_raises_keyerror(self, store):
        """get_character() should raise KeyError for unknown IDs."""
        with pytest.raises(KeyError):
            store.get_character("nonexistent")

    def test_get_card_missing_raises_keyerror(self, store):
        """get_card() should raise KeyError for unknown IDs."""
        with pytest.raises(KeyError):
            store.get_card("nonexistent")

    def test_save_character_png(self, store, char_dir):
        """save_character() should write a valid PNG and make it discoverable."""
        new_card = {**SAMPLE_CARD_V2, "data": {**SAMPLE_CARD_V2["data"], "name": "Aria"}}
        png = _make_character_png(new_card)

        character_id = store.save_character("aria.png", png)

        assert character_id == "aria"
        assert (char_dir / "aria.png").exists()

        detail = store.get_character("aria")
        assert detail.data["name"] == "Aria"

    def test_save_character_json(self, store, char_dir):
        """save_character() should write a valid JSON and make it discoverable."""
        new_card = {**SAMPLE_CARD_V2, "data": {**SAMPLE_CARD_V2["data"], "name": "Thane"}}
        content = json.dumps(new_card).encode("utf-8")

        character_id = store.save_character("thane.json", content)

        assert character_id == "thane"
        assert (char_dir / "thane.json").exists()

    def test_save_rejects_invalid_content(self, store):
        """save_character() should reject files that aren't valid character cards."""
        with pytest.raises(ValueError):
            store.save_character("bad.json", b"not valid json")

    def test_save_rejects_unsupported_format(self, store):
        """save_character() should reject unsupported file extensions."""
        with pytest.raises(ValueError, match="Unsupported file format"):
            store.save_character("char.yaml", b"name: test")

    def test_creates_directory_if_missing(self, tmp_path):
        """CharacterStore should create the characters directory if it doesn't exist."""
        new_dir = tmp_path / "does_not_exist" / "characters"
        settings = Settings(characters_dir=str(new_dir))

        store = CharacterStore(settings)

        assert new_dir.exists()
        assert store.list_characters() == []

    def test_png_takes_precedence_over_json(self, char_dir):
        """When same stem exists as both PNG and JSON, PNG should win."""
        # luna.png already exists — add luna.json
        (char_dir / "luna.json").write_text(json.dumps(SAMPLE_CARD_V2), encoding="utf-8")

        settings = Settings(characters_dir=str(char_dir))
        store = CharacterStore(settings)

        detail = store.get_character("luna")
        assert detail.file_format == "png"

    def test_rescans_on_new_file(self, store, char_dir):
        """list_characters() should detect newly added files."""
        initial = store.list_characters()
        assert len(initial) == 2

        # Add a new character
        new_card = {**SAMPLE_CARD_V2, "data": {**SAMPLE_CARD_V2["data"], "name": "Zara"}}
        (char_dir / "zara.json").write_text(json.dumps(new_card), encoding="utf-8")

        result = store.list_characters()
        assert len(result) == 3


# ---------------------------------------------------------------------------
# Tests — API endpoints
# ---------------------------------------------------------------------------


class TestCharacterEndpoints:
    """Tests for character API endpoints."""

    def test_list_characters_endpoint(self, client, app, char_dir):
        """GET /characters should return a list of character summaries."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        response = client.get("/characters")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        names = {c["name"] for c in data}
        assert "Luna" in names
        assert "Kael" in names

    def test_get_character_endpoint(self, client, app, char_dir):
        """GET /characters/{id} should return full character data."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        response = client.get("/characters/luna")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "luna"
        assert data["spec"] == "chara_card_v2"
        assert data["data"]["name"] == "Luna"

    def test_get_character_not_found(self, client, app, char_dir):
        """GET /characters/{id} should return 404 for unknown IDs."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        response = client.get("/characters/nonexistent")

        assert response.status_code == 404

    def test_upload_png_character(self, client, app, char_dir):
        """POST /characters/upload should accept PNG files and return uuid."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        new_card = {**SAMPLE_CARD_V2, "data": {**SAMPLE_CARD_V2["data"], "name": "Aria"}}
        png = _make_character_png(new_card)

        response = client.post(
            "/characters/upload",
            files={"file": ("aria.png", png, "image/png")},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "aria"
        assert data["name"] == "Aria"
        assert data["file_format"] == "png"
        assert "uuid" in data
        assert len(data["uuid"].split("-")) == 5

    def test_upload_json_character(self, client, app, char_dir):
        """POST /characters/upload should accept JSON files."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        new_card = {**SAMPLE_CARD_V2, "data": {**SAMPLE_CARD_V2["data"], "name": "Thane"}}
        content = json.dumps(new_card).encode("utf-8")

        response = client.post(
            "/characters/upload",
            files={"file": ("thane.json", content, "application/json")},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "thane"
        assert data["name"] == "Thane"

    def test_upload_invalid_file(self, client, app, char_dir):
        """POST /characters/upload should reject invalid character files."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        response = client.post(
            "/characters/upload",
            files={"file": ("bad.json", b"not json", "application/json")},
        )

        assert response.status_code == 422


class TestCharacterUUID:
    """Tests for UUID generation and resolution in CharacterStore."""

    def test_uuid_deterministic(self, store):
        """Same character_id should always produce the same UUID."""
        uuid1 = store.get_uuid("luna")
        uuid2 = store.get_uuid("luna")
        assert uuid1 == uuid2

    def test_uuid_different_for_different_ids(self, store):
        """Different character_ids should produce different UUIDs."""
        uuid_luna = store.get_uuid("luna")
        uuid_kael = store.get_uuid("kael")
        assert uuid_luna != uuid_kael

    def test_resolve_uuid(self, store):
        """resolve_uuid() should return the correct character_id."""
        uuid_str = store.get_uuid("luna")
        assert store.resolve_uuid(uuid_str) == "luna"

    def test_resolve_uuid_unknown(self, store):
        """resolve_uuid() should raise KeyError for unknown UUIDs."""
        with pytest.raises(KeyError):
            store.resolve_uuid("00000000-0000-0000-0000-000000000000")

    def test_get_uuid_unknown(self, store):
        """get_uuid() should raise KeyError for unknown character IDs."""
        with pytest.raises(KeyError):
            store.get_uuid("nonexistent")

    def test_uuid_in_list_response(self, store):
        """list_characters() should include uuid in each summary."""
        result = store.list_characters()
        for c in result:
            assert c.uuid
            # Verify it's a valid UUID format
            assert len(c.uuid.split("-")) == 5

    def test_uuid_in_detail_response(self, store):
        """get_character() should include uuid in the detail."""
        detail = store.get_character("luna")
        assert detail.uuid == store.get_uuid("luna")

    def test_uuid_populated_on_save(self, store, char_dir):
        """save_character() should make the UUID immediately available."""
        new_card = {**SAMPLE_CARD_V2, "data": {**SAMPLE_CARD_V2["data"], "name": "Aria"}}
        png = _make_character_png(new_card)

        store.save_character("aria.png", png)

        uuid_str = store.get_uuid("aria")
        assert uuid_str
        assert store.resolve_uuid(uuid_str) == "aria"


class TestChatWithCharacterId:
    """Tests for character_id resolution in the chat endpoint."""

    def test_chat_with_character_id(self, client, app, mock_llm_client, char_dir):
        """POST /v1/chat/completions with character_id should resolve the character."""
        from rpbot.models import ChatCompletionResponse

        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        mock_llm_client.complete.return_value = ChatCompletionResponse(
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

        response = client.post(
            "/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello Luna!"}],
                "character_id": "luna",
            },
        )

        assert response.status_code == 200
        # Verify the LLM was called (prompt pipeline ran)
        mock_llm_client.complete.assert_called_once()
        # The messages should have been transformed (system prompt injected)
        call_args = mock_llm_client.complete.call_args[0][0]
        assert len(call_args.messages) > 1  # Original + injected system prompt

    def test_chat_with_both_character_id_and_card_returns_422(self, client, app, char_dir):
        """Should reject requests with both character_id and character_card."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        response = client.post(
            "/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "character_id": "luna",
                "character_card": {"spec": "chara_card_v2", "spec_version": "2.0", "data": {}},
            },
        )

        assert response.status_code == 422
        assert "both" in response.json()["detail"].lower()

    def test_chat_with_missing_character_id_returns_404(self, client, app, char_dir):
        """Should return 404 for unknown character_id."""
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)

        response = client.post(
            "/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "character_id": "nonexistent",
            },
        )

        assert response.status_code == 404
