"""Tests for the session manager, API endpoints, and chat integration."""

import base64
import json
import struct
import time
import zlib

import pytest
from rpbot.characters import CharacterStore
from rpbot.config import Settings
from rpbot.models import ChatCompletionResponse, ChatMessage
from rpbot.sessions import SessionManager, _generate_session_id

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
def settings():
    """Default settings for session tests."""
    return Settings()


@pytest.fixture
def manager(settings):
    """Create a fresh SessionManager."""
    return SessionManager(settings)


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
# Tests — SessionManager
# ---------------------------------------------------------------------------


class TestSessionManager:
    """Tests for SessionManager."""

    def test_get_or_create_new_session(self, manager):
        """Should create a new session when none exists."""
        session = manager.get_or_create(
            character_uuid="char-uuid-1",
            character_id="luna",
            user_name="Alice",
        )

        assert session.id
        assert session.character_id == "luna"
        assert session.character_uuid == "char-uuid-1"
        assert session.user_name == "Alice"
        assert session.messages == []
        assert session.created_at > 0

    def test_get_or_create_returns_existing(self, manager):
        """Should return the same session for the same char+user."""
        s1 = manager.get_or_create(
            character_uuid="char-uuid-1",
            character_id="luna",
            user_name="Alice",
        )
        s2 = manager.get_or_create(
            character_uuid="char-uuid-1",
            character_id="luna",
            user_name="Alice",
        )

        assert s1.id == s2.id

    def test_deterministic_session_id(self, manager):
        """Same char_uuid + user_name should produce the same session_id."""
        s1 = manager.get_or_create(
            character_uuid="uuid-1",
            character_id="luna",
            user_name="User",
        )
        expected_id = _generate_session_id("uuid-1", "User")
        assert s1.id == expected_id

    def test_different_users_get_different_sessions(self, manager):
        """Different user names should produce different sessions."""
        s1 = manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")
        s2 = manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Bob")

        assert s1.id != s2.id

    def test_explicit_session_id_override(self, manager):
        """Explicit session_id should override the deterministic one."""
        session = manager.get_or_create(
            session_id="my-custom-session",
            character_uuid="uuid-1",
            character_id="luna",
            user_name="Alice",
        )

        assert session.id == "my-custom-session"

    def test_get_existing_session(self, manager):
        """get() should return a session by ID."""
        created = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )

        found = manager.get(created.id)
        assert found is not None
        assert found.id == created.id

    def test_get_nonexistent_returns_none(self, manager):
        """get() should return None for unknown IDs."""
        assert manager.get("nonexistent") is None

    def test_reset_clears_messages(self, manager):
        """reset() should clear messages but preserve the session."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        session.messages.append(ChatMessage(role="user", content="Hello"))
        session.messages.append(ChatMessage(role="assistant", content="Hi"))

        reset = manager.reset(session.id)

        assert reset is not None
        assert reset.messages == []
        assert reset.id == session.id  # Same session object
        assert reset.character_id == "luna"

    def test_reset_nonexistent_returns_none(self, manager):
        """reset() should return None for unknown IDs."""
        assert manager.reset("nonexistent") is None

    def test_delete_session(self, manager):
        """delete() should remove the session."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )

        assert manager.delete(session.id) is True
        assert manager.get(session.id) is None

    def test_delete_nonexistent_returns_false(self, manager):
        """delete() should return False for unknown IDs."""
        assert manager.delete("nonexistent") is False

    def test_delete_message_user(self, manager):
        """delete_message() should remove a user message."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        session.messages.append(ChatMessage(role="user", content="hello"))
        session.messages.append(ChatMessage(role="assistant", content="hi there"))

        result = manager.delete_message(session.id, 0)
        assert result is not None
        assert len(result.messages) == 1
        assert result.messages[0].role == "assistant"

    def test_delete_message_assistant_removes_exchange(self, manager):
        """delete_message() on an assistant msg should also remove the exchange."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        manager.append_exchange(
            session.id,
            [ChatMessage(role="user", content="hello")],
            ChatMessage(role="assistant", content="hi there"),
        )
        assert len(session.messages) == 2
        assert len(session.exchanges) == 1

        result = manager.delete_message(session.id, 1)  # delete assistant msg
        assert result is not None
        assert len(result.messages) == 1
        assert len(result.exchanges) == 0

    def test_delete_message_out_of_range(self, manager):
        """delete_message() should return None for out-of-range index."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        assert manager.delete_message(session.id, 5) is None

    def test_delete_message_nonexistent_session(self, manager):
        """delete_message() should return None for unknown session."""
        assert manager.delete_message("nonexistent", 0) is None

    def test_list_sessions(self, manager):
        """list_sessions() should return all sessions."""
        manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")
        manager.get_or_create(character_uuid="uuid-2", character_id="kael", user_name="Bob")

        result = manager.list_sessions()
        assert len(result) == 2

    def test_list_sessions_filter_by_character(self, manager):
        """list_sessions() should filter by character_uuid."""
        manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")
        manager.get_or_create(character_uuid="uuid-2", character_id="kael", user_name="Bob")

        result = manager.list_sessions(character_uuid="uuid-1")
        assert len(result) == 1
        assert result[0].character_id == "luna"

    def test_append_exchange(self, manager):
        """append_exchange() should store user messages + assistant reply."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )

        manager.append_exchange(
            session.id,
            [ChatMessage(role="user", content="Hello Luna!")],
            ChatMessage(role="assistant", content="Greetings, traveler."),
        )

        assert len(session.messages) == 2
        assert session.messages[0].role == "user"
        assert session.messages[0].content == "Hello Luna!"
        assert session.messages[1].role == "assistant"
        assert session.messages[1].content == "Greetings, traveler."

    def test_append_exchange_filters_system_messages(self, manager):
        """append_exchange() should skip system messages from user_messages."""
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )

        manager.append_exchange(
            session.id,
            [
                ChatMessage(role="system", content="You are helpful"),
                ChatMessage(role="user", content="Hello"),
            ],
            ChatMessage(role="assistant", content="Hi"),
        )

        # System message should be filtered, only user + assistant
        assert len(session.messages) == 2
        assert session.messages[0].role == "user"
        assert session.messages[1].role == "assistant"

    def test_cleanup_expired_sessions(self):
        """_cleanup_expired() should remove sessions past TTL."""
        settings = Settings(session_ttl=1)  # 1 second TTL
        manager = SessionManager(settings)

        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        # Backdate the session
        session.last_active = time.time() - 2

        removed = manager._cleanup_expired()

        assert removed == 1
        assert manager.get(session.id) is None

    def test_cleanup_keeps_active_sessions(self):
        """_cleanup_expired() should keep sessions within TTL."""
        settings = Settings(session_ttl=3600)  # 1 hour TTL
        manager = SessionManager(settings)

        manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")

        removed = manager._cleanup_expired()
        assert removed == 0

    def test_cleanup_noop_when_ttl_zero(self, manager):
        """_cleanup_expired() should do nothing when TTL is 0."""
        manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")
        assert manager._cleanup_expired() == 0

    def test_create_with_messages(self, manager):
        """create_with_messages() should create a session with pre-populated messages."""
        messages = [
            ChatMessage(role="user", content="Hello"),
            ChatMessage(role="assistant", content="Hi there"),
        ]
        session = manager.create_with_messages(
            character_uuid="uuid-1",
            character_id="luna",
            user_name="Alice",
            messages=messages,
        )

        assert session.character_id == "luna"
        assert session.user_name == "Alice"
        assert len(session.messages) == 2
        assert session.messages[0].content == "Hello"
        assert session.messages[1].content == "Hi there"

    def test_create_with_messages_replaces_existing(self, manager):
        """create_with_messages() should replace an existing session with the same ID."""
        s1 = manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")
        s1.messages.append(ChatMessage(role="user", content="old"))

        messages = [ChatMessage(role="user", content="new")]
        s2 = manager.create_with_messages(
            character_uuid="uuid-1",
            character_id="luna",
            user_name="Alice",
            messages=messages,
        )

        assert s2.id == s1.id
        assert len(s2.messages) == 1
        assert s2.messages[0].content == "new"

    def test_create_with_messages_explicit_id(self, manager):
        """create_with_messages() should use explicit session_id when provided."""
        session = manager.create_with_messages(
            character_uuid="uuid-1",
            character_id="luna",
            user_name="Alice",
            messages=[],
            session_id="custom-import-session",
        )

        assert session.id == "custom-import-session"
        assert manager.get("custom-import-session") is not None


# ---------------------------------------------------------------------------
# Tests — Session API endpoints
# ---------------------------------------------------------------------------


class TestSessionEndpoints:
    """Tests for session API endpoints."""

    def _setup(self, app, char_dir):
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)
        app.state.session_manager = SessionManager(settings)
        return app.state.session_manager

    def test_list_sessions_empty(self, client, app, char_dir):
        """GET /v1/sessions should return empty list when no sessions exist."""
        self._setup(app, char_dir)

        response = client.get("/v1/sessions")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_sessions_with_data(self, client, app, char_dir):
        """GET /v1/sessions should return session summaries."""
        manager = self._setup(app, char_dir)
        manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")

        response = client.get("/v1/sessions")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["character_id"] == "luna"
        assert data[0]["user_name"] == "Alice"

    def test_list_sessions_filter(self, client, app, char_dir):
        """GET /v1/sessions?character_uuid=... should filter."""
        manager = self._setup(app, char_dir)
        manager.get_or_create(character_uuid="uuid-1", character_id="luna", user_name="Alice")
        manager.get_or_create(character_uuid="uuid-2", character_id="kael", user_name="Bob")

        response = client.get("/v1/sessions?character_uuid=uuid-1")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    def test_get_session(self, client, app, char_dir):
        """GET /v1/sessions/{id} should return full session data."""
        manager = self._setup(app, char_dir)
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        session.messages.append(ChatMessage(role="user", content="Hello"))

        response = client.get(f"/v1/sessions/{session.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == session.id
        assert len(data["messages"]) == 1

    def test_get_session_not_found(self, client, app, char_dir):
        """GET /v1/sessions/{id} should return 404 for unknown sessions."""
        self._setup(app, char_dir)

        response = client.get("/v1/sessions/nonexistent")
        assert response.status_code == 404

    def test_delete_session(self, client, app, char_dir):
        """DELETE /v1/sessions/{id} should remove the session."""
        manager = self._setup(app, char_dir)
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )

        response = client.delete(f"/v1/sessions/{session.id}")
        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify it's gone
        response = client.get(f"/v1/sessions/{session.id}")
        assert response.status_code == 404

    def test_delete_session_not_found(self, client, app, char_dir):
        """DELETE /v1/sessions/{id} should return 404 for unknown sessions."""
        self._setup(app, char_dir)

        response = client.delete("/v1/sessions/nonexistent")
        assert response.status_code == 404

    def test_delete_message(self, client, app, char_dir):
        """DELETE /v1/sessions/{id}/messages/{index} should remove the message."""
        manager = self._setup(app, char_dir)
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )
        session.messages.append(ChatMessage(role="user", content="Hello"))
        session.messages.append(ChatMessage(role="assistant", content="Hi!"))

        response = client.delete(f"/v1/sessions/{session.id}/messages/0")
        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify message was removed
        response = client.get(f"/v1/sessions/{session.id}")
        assert len(response.json()["messages"]) == 1
        assert response.json()["messages"][0]["role"] == "assistant"

    def test_delete_message_not_found(self, client, app, char_dir):
        """DELETE /v1/sessions/{id}/messages/{index} should 404 for bad index."""
        manager = self._setup(app, char_dir)
        session = manager.get_or_create(
            character_uuid="uuid-1", character_id="luna", user_name="Alice"
        )

        response = client.delete(f"/v1/sessions/{session.id}/messages/99")
        assert response.status_code == 404

    def test_create_session_with_messages(self, client, app, char_dir):
        """POST /v1/sessions should create a session with pre-populated messages."""
        self._setup(app, char_dir)

        response = client.post(
            "/v1/sessions",
            json={
                "character_uuid": "uuid-1",
                "character_id": "luna",
                "user_name": "Alice",
                "messages": [
                    {"role": "user", "content": "Hello"},
                    {"role": "assistant", "content": "Hi there"},
                ],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["character_id"] == "luna"
        assert data["user_name"] == "Alice"
        assert len(data["messages"]) == 2
        assert data["messages"][0]["content"] == "Hello"

    def test_create_session_empty_messages(self, client, app, char_dir):
        """POST /v1/sessions with no messages should create an empty session."""
        self._setup(app, char_dir)

        response = client.post(
            "/v1/sessions",
            json={
                "character_uuid": "uuid-2",
                "character_id": "kael",
                "user_name": "Bob",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["character_id"] == "kael"
        assert len(data["messages"]) == 0

    def test_create_session_with_explicit_id(self, client, app, char_dir):
        """POST /v1/sessions with explicit session_id should use it."""
        self._setup(app, char_dir)

        response = client.post(
            "/v1/sessions",
            json={
                "character_uuid": "uuid-1",
                "character_id": "luna",
                "user_name": "Alice",
                "session_id": "my-import-session",
                "messages": [{"role": "user", "content": "test"}],
            },
        )

        assert response.status_code == 201
        assert response.json()["id"] == "my-import-session"

        # Verify it's retrievable
        get_response = client.get("/v1/sessions/my-import-session")
        assert get_response.status_code == 200


# ---------------------------------------------------------------------------
# Tests — Session integration in character chat
# ---------------------------------------------------------------------------


class TestSessionChatIntegration:
    """Tests for session integration in the character chat endpoint."""

    def _mock_complete_response(self, content="Greetings, traveler."):
        return ChatCompletionResponse(
            id="chatcmpl-test",
            created=1700000000,
            model="test-model",
            choices=[
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
        )

    def _setup(self, app, char_dir):
        settings = Settings(characters_dir=str(char_dir))
        app.state.character_store = CharacterStore(settings)
        app.state.session_manager = SessionManager(settings)
        return app.state.session_manager

    def test_chat_creates_session(self, client, app, mock_llm_client, char_dir, store, luna_uuid):
        """First chat should auto-create a session and return session_id."""
        manager = self._setup(app, char_dir)
        app.state.character_store = store
        mock_llm_client.complete.return_value = self._mock_complete_response()

        response = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={"messages": [{"role": "user", "content": "Hello Luna!"}]},
        )

        assert response.status_code == 200
        data = response.json()
        assert "rpbot" in data
        assert data["rpbot"]["session_id"] is not None

        # Session should exist in manager
        session_id = data["rpbot"]["session_id"]
        session = manager.get(session_id)
        assert session is not None
        assert len(session.messages) == 2  # user + assistant

    def test_chat_resumes_session(self, client, app, mock_llm_client, char_dir, store, luna_uuid):
        """Second chat with same char+user should resume the session."""
        manager = self._setup(app, char_dir)
        app.state.character_store = store

        # First request
        mock_llm_client.complete.return_value = self._mock_complete_response("First reply.")
        r1 = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={"messages": [{"role": "user", "content": "Hello Luna!"}]},
        )
        session_id = r1.json()["rpbot"]["session_id"]

        # Second request — should prepend history
        mock_llm_client.complete.return_value = self._mock_complete_response("Second reply.")
        r2 = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={"messages": [{"role": "user", "content": "Tell me more."}]},
        )

        assert r2.json()["rpbot"]["session_id"] == session_id

        # Session should now have 4 messages (2 per exchange)
        session = manager.get(session_id)
        assert len(session.messages) == 4

        # Verify the LLM received history (more messages than just the new one)
        call_args = mock_llm_client.complete.call_args[0][0]
        # Should have system prompt + history + new message
        assert len(call_args.messages) > 2

    def test_chat_with_explicit_session_id(
        self, client, app, mock_llm_client, char_dir, store, luna_uuid
    ):
        """Explicit session_id should be used instead of auto-generated one."""
        self._setup(app, char_dir)
        app.state.character_store = store
        mock_llm_client.complete.return_value = self._mock_complete_response()

        response = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hello"}],
                "session_id": "my-custom-session",
            },
        )

        assert response.status_code == 200
        assert response.json()["rpbot"]["session_id"] == "my-custom-session"

    def test_chat_with_reset_session(
        self, client, app, mock_llm_client, char_dir, store, luna_uuid
    ):
        """reset_session=true should clear history before processing."""
        manager = self._setup(app, char_dir)
        app.state.character_store = store

        # Create a session with some history
        mock_llm_client.complete.return_value = self._mock_complete_response()
        r1 = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={"messages": [{"role": "user", "content": "First message"}]},
        )
        session_id = r1.json()["rpbot"]["session_id"]
        session = manager.get(session_id)
        assert len(session.messages) == 2

        # Reset and send new message
        mock_llm_client.complete.return_value = self._mock_complete_response("Fresh start.")
        r2 = client.post(
            f"/v1/characters/{luna_uuid}/chat/completions",
            json={
                "messages": [{"role": "user", "content": "New beginning"}],
                "session_id": session_id,
                "reset_session": True,
            },
        )

        assert r2.status_code == 200
        # After reset + new exchange, should have exactly 2 messages
        session = manager.get(session_id)
        assert len(session.messages) == 2
        assert session.messages[0].content == "New beginning"
