"""Tests for the lorebook store, API endpoints, and converter functions."""

import json

import pytest
from rpbot.characters import CharacterStore
from rpbot.config import Settings
from rpbot.lore import (
    LoreBook,
    LoreEntry,
    LoreStore,
    lore_entry_to_world_info,
    lorebook_to_world_info_entries,
)
from rpbot.models import ChatCompletionResponse

# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

SAMPLE_LOREBOOK = {
    "entries": {
        "0": {
            "uid": 0,
            "key": ["Eldoria", "kingdom"],
            "keysecondary": [],
            "comment": "The Kingdom",
            "content": "Eldoria is a vast kingdom ruled by the Silver Council.",
            "constant": False,
            "selective": False,
            "order": 100,
            "position": 0,
            "disable": False,
            "caseSensitive": False,
        },
        "1": {
            "uid": 1,
            "key": ["magic", "arcane"],
            "keysecondary": ["spell", "ritual"],
            "comment": "Magic System",
            "content": "Magic in Eldoria draws from ley lines beneath the earth.",
            "constant": False,
            "selective": True,
            "order": 50,
            "position": 1,
            "disable": False,
            "caseSensitive": False,
        },
        "2": {
            "uid": 2,
            "key": [],
            "keysecondary": [],
            "comment": "Always active",
            "content": "The year is 3042 of the Third Age.",
            "constant": True,
            "selective": False,
            "order": 200,
            "position": 0,
            "disable": False,
            "caseSensitive": False,
        },
        "3": {
            "uid": 3,
            "key": ["disabled entry"],
            "keysecondary": [],
            "comment": "Disabled",
            "content": "This should not appear.",
            "constant": False,
            "selective": False,
            "order": 10,
            "position": 0,
            "disable": True,
            "caseSensitive": False,
        },
    }
}

SAMPLE_LOREBOOK_B = {
    "entries": {
        "0": {
            "uid": 0,
            "key": ["dragon"],
            "keysecondary": [],
            "comment": "Dragons",
            "content": "Dragons are ancient beings of immense power.",
            "constant": False,
            "selective": False,
            "order": 100,
            "position": 0,
            "disable": False,
        }
    }
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def lore_dir(tmp_path):
    """Create a temp lore directory with sample lorebook files."""
    lore = tmp_path / "lore"
    lore.mkdir()
    (lore / "eldoria.json").write_text(json.dumps(SAMPLE_LOREBOOK), encoding="utf-8")
    (lore / "bestiary.json").write_text(json.dumps(SAMPLE_LOREBOOK_B), encoding="utf-8")
    return lore


@pytest.fixture
def store(lore_dir):
    """Create a LoreStore pointing at the temp directory."""
    settings = Settings(lore_dir=str(lore_dir))
    return LoreStore(settings)


# ---------------------------------------------------------------------------
# Tests — ST ↔ RPBot converters
# ---------------------------------------------------------------------------


class TestLoreConverters:
    """Tests for SillyTavern ↔ RPBot world info converters."""

    def test_lore_entry_to_world_info_basic(self):
        """Basic field mapping from ST to RPBot format."""
        entry = LoreEntry(
            uid=0,
            key=["kingdom", "Eldoria"],
            keysecondary=["council"],
            content="A great kingdom.",
            constant=False,
            selective=True,
            order=100,
            position=0,
            disable=False,
            caseSensitive=True,
        )
        wi = lore_entry_to_world_info(entry)

        assert wi.keys == ["kingdom", "Eldoria"]
        assert wi.secondary_keys == ["council"]
        assert wi.content == "A great kingdom."
        assert wi.enabled is True
        assert wi.selective is True
        assert wi.constant is False
        assert wi.case_sensitive is True
        assert wi.position == "before_char"
        assert wi.insertion_order == 100

    def test_lore_entry_disable_maps_to_enabled(self):
        """disable=True should map to enabled=False."""
        entry = LoreEntry(disable=True)
        wi = lore_entry_to_world_info(entry)
        assert wi.enabled is False

    def test_lore_entry_position_mapping(self):
        """Position int 0 → before_char, 1 → after_char."""
        before = LoreEntry(position=0)
        after = LoreEntry(position=1)
        assert lore_entry_to_world_info(before).position == "before_char"
        assert lore_entry_to_world_info(after).position == "after_char"

    def test_lore_entry_unknown_position_defaults_to_before(self):
        """Unknown position values should default to before_char."""
        entry = LoreEntry(position=99)
        assert lore_entry_to_world_info(entry).position == "before_char"

    def test_lorebook_to_world_info_entries(self):
        """Convert a full lorebook to a list of WorldInfoEntry."""
        book = LoreBook.model_validate(SAMPLE_LOREBOOK)
        entries = lorebook_to_world_info_entries(book)

        assert len(entries) == 4  # All entries, including disabled
        # Disabled entry should have enabled=False
        disabled = [e for e in entries if not e.enabled]
        assert len(disabled) == 1

    def test_empty_lorebook_conversion(self):
        """Empty lorebook should produce empty list."""
        book = LoreBook(entries={})
        assert lorebook_to_world_info_entries(book) == []


# ---------------------------------------------------------------------------
# Tests — LoreStore
# ---------------------------------------------------------------------------


class TestLoreStore:
    """Tests for LoreStore."""

    def test_lists_lorebooks(self, store):
        """list_lorebooks() should return summaries for all lorebooks."""
        result = store.list_lorebooks()
        assert len(result) == 2
        ids = {book.id for book in result}
        assert "eldoria" in ids
        assert "bestiary" in ids

    def test_list_includes_entry_count(self, store):
        """list_lorebooks() should include entry counts."""
        result = store.list_lorebooks()
        by_id = {book.id: book for book in result}
        assert by_id["eldoria"].entry_count == 4
        assert by_id["bestiary"].entry_count == 1

    def test_list_includes_uuid(self, store):
        """list_lorebooks() should include UUIDs."""
        result = store.list_lorebooks()
        for book in result:
            assert book.uuid
            assert len(book.uuid.split("-")) == 5

    def test_get_lorebook(self, store):
        """get_lorebook() should return full lorebook data."""
        detail = store.get_lorebook("eldoria")
        assert detail.id == "eldoria"
        assert len(detail.entries) == 4
        assert "0" in detail.entries

    def test_get_lorebook_missing_raises_keyerror(self, store):
        """get_lorebook() should raise KeyError for unknown IDs."""
        with pytest.raises(KeyError):
            store.get_lorebook("nonexistent")

    def test_get_world_info_entries(self, store):
        """get_world_info_entries() should return converted WorldInfoEntry list."""
        entries = store.get_world_info_entries("eldoria")
        assert len(entries) == 4
        # Check one entry was converted correctly
        kingdom = [e for e in entries if "Eldoria" in e.keys]
        assert len(kingdom) == 1
        assert kingdom[0].position == "before_char"

    def test_get_world_info_entries_missing_raises_keyerror(self, store):
        """get_world_info_entries() should raise KeyError for unknown IDs."""
        with pytest.raises(KeyError):
            store.get_world_info_entries("nonexistent")

    def test_save_lorebook(self, store, lore_dir):
        """save_lorebook() should write a valid JSON and make it discoverable."""
        new_book = {"entries": {"0": {"uid": 0, "key": ["test"], "content": "Test entry."}}}
        content = json.dumps(new_book).encode("utf-8")

        lore_id = store.save_lorebook("test-lore.json", content)

        assert lore_id == "test-lore"
        assert (lore_dir / "test-lore.json").exists()
        detail = store.get_lorebook("test-lore")
        assert len(detail.entries) == 1

    def test_save_rejects_non_json(self, store):
        """save_lorebook() should reject non-.json files."""
        with pytest.raises(ValueError, match="Unsupported file format"):
            store.save_lorebook("lore.yaml", b"entries: {}")

    def test_save_rejects_invalid_json(self, store):
        """save_lorebook() should reject invalid JSON content."""
        with pytest.raises(ValueError, match="Invalid lorebook"):
            store.save_lorebook("bad.json", b"not valid json")

    def test_delete_lorebook(self, store, lore_dir):
        """delete_lorebook() should remove the file and index entry."""
        assert store.delete_lorebook("eldoria") is True
        assert not (lore_dir / "eldoria.json").exists()
        with pytest.raises(KeyError):
            store.get_lorebook("eldoria")

    def test_delete_nonexistent_returns_false(self, store):
        """delete_lorebook() should return False for unknown IDs."""
        assert store.delete_lorebook("nonexistent") is False

    def test_replace_lorebook(self, store):
        """replace_lorebook() should update the file content."""
        new_content = json.dumps(SAMPLE_LOREBOOK_B).encode("utf-8")
        store.replace_lorebook("eldoria", new_content)

        detail = store.get_lorebook("eldoria")
        assert len(detail.entries) == 1  # Was 4, now 1

    def test_replace_nonexistent_raises_keyerror(self, store):
        """replace_lorebook() should raise KeyError for unknown IDs."""
        with pytest.raises(KeyError):
            store.replace_lorebook("nonexistent", b'{"entries": {}}')

    def test_replace_invalid_content_raises_valueerror(self, store):
        """replace_lorebook() should reject invalid content."""
        with pytest.raises(ValueError):
            store.replace_lorebook("eldoria", b"not json")

    def test_uuid_deterministic(self, store):
        """Same lore_id should always produce the same UUID."""
        uuid1 = store.get_uuid("eldoria")
        uuid2 = store.get_uuid("eldoria")
        assert uuid1 == uuid2

    def test_uuid_different_for_different_ids(self, store):
        """Different lore_ids should produce different UUIDs."""
        assert store.get_uuid("eldoria") != store.get_uuid("bestiary")

    def test_resolve_uuid(self, store):
        """resolve_uuid() should return the correct lore_id."""
        uuid_str = store.get_uuid("eldoria")
        assert store.resolve_uuid(uuid_str) == "eldoria"

    def test_creates_directory_if_missing(self, tmp_path):
        """LoreStore should create the lore directory if it doesn't exist."""
        new_dir = tmp_path / "does_not_exist" / "lore"
        settings = Settings(lore_dir=str(new_dir))
        lore_store = LoreStore(settings)
        assert new_dir.exists()
        assert lore_store.list_lorebooks() == []

    def test_rescans_on_new_file(self, store, lore_dir):
        """list_lorebooks() should detect newly added files."""
        initial = store.list_lorebooks()
        assert len(initial) == 2

        new_book = {"entries": {}}
        (lore_dir / "new-lore.json").write_text(json.dumps(new_book), encoding="utf-8")

        result = store.list_lorebooks()
        assert len(result) == 3


# ---------------------------------------------------------------------------
# Tests — collect_extra_entries()
# ---------------------------------------------------------------------------


class TestCollectExtraEntries:
    """Tests for LoreStore.collect_extra_entries()."""

    def test_per_request_lore(self, store):
        """Per-request lore_ids should load entries."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = ["eldoria"]
        entries = store.collect_extra_entries(request)
        assert len(entries) == 4  # All entries from eldoria lorebook

    def test_global_lore(self, store):
        """Global lore setting should load entries."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = []
        settings = MagicMock()
        settings.global_lore = "eldoria"
        entries = store.collect_extra_entries(request, settings=settings)
        assert len(entries) == 4

    def test_deduplication(self, store):
        """Same lore_id from global + per-request should load only once."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = ["eldoria"]
        settings = MagicMock()
        settings.global_lore = "eldoria"
        entries = store.collect_extra_entries(request, settings=settings)
        assert len(entries) == 4  # Not 8 (deduped)

    def test_multiple_lore_ids(self, store):
        """Multiple lore_ids should merge entries from all lorebooks."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = ["eldoria", "bestiary"]
        entries = store.collect_extra_entries(request)
        assert len(entries) == 5  # 4 from eldoria + 1 from bestiary

    def test_missing_lore_id_skipped(self, store):
        """Unknown lore_ids should be skipped without error."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = ["nonexistent", "eldoria"]
        entries = store.collect_extra_entries(request)
        assert len(entries) == 4  # Only eldoria entries

    def test_empty_request(self, store):
        """No lore_ids and no settings should return empty."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = []
        entries = store.collect_extra_entries(request)
        assert entries == []

    def test_character_bound_lore(self, store):
        """Character card extensions.world should load entries."""
        from unittest.mock import MagicMock

        request = MagicMock()
        request.lore_ids = []
        card = MagicMock()
        card_v2 = MagicMock()
        card_v2.extensions = {"world": "eldoria", "extra_lore": ["bestiary"]}
        card.as_v2.return_value = card_v2
        entries = store.collect_extra_entries(request, character_card=card)
        assert len(entries) == 5  # 4 from eldoria + 1 from bestiary


# ---------------------------------------------------------------------------
# Tests — API endpoints
# ---------------------------------------------------------------------------


class TestLoreEndpoints:
    """Tests for lore API endpoints."""

    def _setup_store(self, app, lore_dir):
        settings = Settings(lore_dir=str(lore_dir))
        app.state.lore_store = LoreStore(settings)

    def test_list_lorebooks_endpoint(self, client, app, lore_dir):
        """GET /lore should return a list of lorebook summaries."""
        self._setup_store(app, lore_dir)

        response = client.get("/lore")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        ids = {book["id"] for book in data}
        assert "eldoria" in ids

    def test_get_lorebook_endpoint(self, client, app, lore_dir):
        """GET /lore/{id} should return full lorebook data."""
        self._setup_store(app, lore_dir)

        response = client.get("/lore/eldoria")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "eldoria"
        assert len(data["entries"]) == 4

    def test_get_lorebook_not_found(self, client, app, lore_dir):
        """GET /lore/{id} should return 404 for unknown IDs."""
        self._setup_store(app, lore_dir)

        response = client.get("/lore/nonexistent")
        assert response.status_code == 404

    def test_upload_lorebook(self, client, app, lore_dir):
        """POST /lore/upload should accept JSON files."""
        self._setup_store(app, lore_dir)

        new_book = {"entries": {"0": {"uid": 0, "key": ["test"], "content": "Test."}}}
        content = json.dumps(new_book).encode("utf-8")

        response = client.post(
            "/lore/upload",
            files={"file": ("test-lore.json", content, "application/json")},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["id"] == "test-lore"
        assert data["entry_count"] == 1
        assert "uuid" in data

    def test_upload_invalid_file(self, client, app, lore_dir):
        """POST /lore/upload should reject invalid content."""
        self._setup_store(app, lore_dir)

        response = client.post(
            "/lore/upload",
            files={"file": ("bad.json", b"not json", "application/json")},
        )
        assert response.status_code == 422

    def test_delete_lorebook_endpoint(self, client, app, lore_dir):
        """DELETE /lore/{id} should delete the lorebook."""
        self._setup_store(app, lore_dir)

        response = client.delete("/lore/eldoria")

        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify it's gone
        response = client.get("/lore/eldoria")
        assert response.status_code == 404

    def test_delete_nonexistent(self, client, app, lore_dir):
        """DELETE /lore/{id} should return 404 for unknown IDs."""
        self._setup_store(app, lore_dir)

        response = client.delete("/lore/nonexistent")
        assert response.status_code == 404

    def test_replace_lorebook_endpoint(self, client, app, lore_dir):
        """PUT /lore/{id} should replace lorebook content."""
        self._setup_store(app, lore_dir)

        new_content = json.dumps(SAMPLE_LOREBOOK_B)
        response = client.put(
            "/lore/eldoria",
            content=new_content,
            headers={"content-type": "application/json"},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["entries"]) == 1

    def test_replace_nonexistent_endpoint(self, client, app, lore_dir):
        """PUT /lore/{id} should return 404 for unknown IDs."""
        self._setup_store(app, lore_dir)

        response = client.put(
            "/lore/nonexistent",
            content=json.dumps(SAMPLE_LOREBOOK_B),
            headers={"content-type": "application/json"},
        )
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Tests — Lore integration with prompt pipeline
# ---------------------------------------------------------------------------


class TestLorePromptIntegration:
    """Tests for lore integration in the chat endpoint."""

    def _make_char_dir(self, tmp_path):
        """Create a temp characters dir with a simple character."""
        import base64
        import struct
        import zlib

        chars = tmp_path / "characters"
        chars.mkdir()

        card = {
            "spec": "chara_card_v2",
            "spec_version": "2.0",
            "data": {
                "name": "Luna",
                "description": "An elven seer.",
                "personality": "Wise.",
                "scenario": "",
                "first_mes": "",
                "mes_example": "",
                "creator_notes": "",
                "system_prompt": "",
                "post_history_instructions": "",
                "alternate_greetings": [],
                "tags": [],
                "creator": "",
                "character_version": "1.0",
                "extensions": {},
            },
        }

        # Build minimal PNG
        png_sig = b"\x89PNG\r\n\x1a\n"
        ihdr_data = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
        ihdr_crc = zlib.crc32(b"IHDR" + ihdr_data) & 0xFFFFFFFF
        ihdr = struct.pack(">I", len(ihdr_data)) + b"IHDR" + ihdr_data + struct.pack(">I", ihdr_crc)

        card_b64 = base64.b64encode(json.dumps(card).encode()).decode("ascii")
        text_data = b"chara\x00" + card_b64.encode("latin-1")
        text_crc = zlib.crc32(b"tEXt" + text_data) & 0xFFFFFFFF
        text = struct.pack(">I", len(text_data)) + b"tEXt" + text_data + struct.pack(">I", text_crc)

        iend_crc = zlib.crc32(b"IEND") & 0xFFFFFFFF
        iend = struct.pack(">I", 0) + b"IEND" + struct.pack(">I", iend_crc)

        (chars / "luna.png").write_bytes(png_sig + ihdr + text + iend)
        return chars

    def test_chat_with_lore_ids(self, client, app, mock_llm_client, tmp_path, lore_dir):
        """POST /v1/chat/completions with lore_ids should inject lore entries."""
        char_dir = self._make_char_dir(tmp_path)
        app.state.character_store = CharacterStore(Settings(characters_dir=str(char_dir)))
        app.state.lore_store = LoreStore(Settings(lore_dir=str(lore_dir)))

        mock_llm_client.complete.return_value = ChatCompletionResponse(
            id="chatcmpl-test",
            created=1700000000,
            model="test-model",
            choices=[
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Greetings."},
                    "finish_reason": "stop",
                }
            ],
        )

        response = client.post(
            "/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Tell me about Eldoria"}],
                "character_id": "luna",
                "lore_ids": ["eldoria"],
            },
        )

        assert response.status_code == 200

        # Verify the LLM was called with lore-enriched prompt
        mock_llm_client.complete.assert_called_once()
        call_args = mock_llm_client.complete.call_args[0][0]
        # The system prompt should contain lore content (keyword "Eldoria" matched)
        system_msgs = [m for m in call_args.messages if m.role == "system"]
        assert any("Eldoria" in m.content for m in system_msgs)

    def test_chat_with_missing_lore_id_still_works(
        self, client, app, mock_llm_client, tmp_path, lore_dir
    ):
        """A missing lore_id should be skipped, not cause an error."""
        char_dir = self._make_char_dir(tmp_path)
        app.state.character_store = CharacterStore(Settings(characters_dir=str(char_dir)))
        app.state.lore_store = LoreStore(Settings(lore_dir=str(lore_dir)))

        mock_llm_client.complete.return_value = ChatCompletionResponse(
            id="chatcmpl-test",
            created=1700000000,
            model="test-model",
            choices=[
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "Hello."},
                    "finish_reason": "stop",
                }
            ],
        )

        response = client.post(
            "/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "character_id": "luna",
                "lore_ids": ["nonexistent-lore"],
            },
        )

        # Should succeed despite missing lorebook
        assert response.status_code == 200
