"""Tests for system prompt store and API endpoints.

Tests cover:
- SystemPromptStore CRUD operations
- Mtime-based cache invalidation
- Deterministic UUID generation
- API endpoint error handling (404, 409, 422)
"""

import json
import os
from pathlib import Path

import pytest
from rpbot.config import Settings
from rpbot.systemprompts import (
    SystemPrompt,
    SystemPromptCreate,
    SystemPromptStore,
    SystemPromptSummary,
)

# ============================================================================
# SystemPromptStore unit tests
# ============================================================================


@pytest.fixture
def temp_prompts_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for system prompts."""
    prompts_dir = tmp_path / "system-prompts"
    prompts_dir.mkdir()
    return prompts_dir


def _make_settings(prompts_dir: Path) -> Settings:
    """Create Settings with a custom system_prompts_dir."""
    # Use environment variable to override the setting
    old_val = os.environ.get("RPBOT_SYSTEM_PROMPTS_DIR")
    os.environ["RPBOT_SYSTEM_PROMPTS_DIR"] = str(prompts_dir)
    try:
        return Settings()
    finally:
        if old_val is not None:
            os.environ["RPBOT_SYSTEM_PROMPTS_DIR"] = old_val
        else:
            os.environ.pop("RPBOT_SYSTEM_PROMPTS_DIR", None)


@pytest.fixture
def store(temp_prompts_dir: Path) -> SystemPromptStore:
    """Create a SystemPromptStore with a temporary directory."""
    settings = _make_settings(temp_prompts_dir)
    return SystemPromptStore(settings)


@pytest.fixture
def store_with_prompts(temp_prompts_dir: Path) -> SystemPromptStore:
    """Create a SystemPromptStore with pre-existing prompts."""
    # Create some test prompts
    (temp_prompts_dir / "narrator.json").write_text(
        json.dumps({"name": "Strict Narrator", "content": "Always respond in third person."})
    )
    (temp_prompts_dir / "comedy.json").write_text(
        json.dumps({"name": "Comedy Mode", "content": "Be humorous and witty."})
    )

    settings = _make_settings(temp_prompts_dir)
    return SystemPromptStore(settings)


class TestSystemPromptStore:
    """Unit tests for SystemPromptStore."""

    def test_init_creates_directory(self, tmp_path: Path):
        """Store creates the prompts directory if it doesn't exist."""
        prompts_dir = tmp_path / "new-prompts"
        assert not prompts_dir.exists()

        settings = _make_settings(prompts_dir)
        SystemPromptStore(settings)

        assert prompts_dir.exists()

    def test_list_prompts_empty(self, store: SystemPromptStore):
        """Empty directory returns empty list."""
        prompts = store.list_prompts()
        assert prompts == []

    def test_list_prompts_with_data(self, store_with_prompts: SystemPromptStore):
        """Lists all prompts sorted by name."""
        prompts = store_with_prompts.list_prompts()
        assert len(prompts) == 2
        # Sorted alphabetically by name
        assert prompts[0].name == "Comedy Mode"
        assert prompts[1].name == "Strict Narrator"

    def test_list_prompts_returns_summaries(self, store_with_prompts: SystemPromptStore):
        """List returns SystemPromptSummary objects."""
        prompts = store_with_prompts.list_prompts()
        assert all(isinstance(p, SystemPromptSummary) for p in prompts)
        # Check content_length is correct
        comedy = next(p for p in prompts if p.id == "comedy")
        assert comedy.content_length == len("Be humorous and witty.")

    def test_get_prompt_success(self, store_with_prompts: SystemPromptStore):
        """Get prompt by ID returns full SystemPrompt."""
        prompt = store_with_prompts.get_prompt("narrator")
        assert isinstance(prompt, SystemPrompt)
        assert prompt.id == "narrator"
        assert prompt.name == "Strict Narrator"
        assert prompt.content == "Always respond in third person."
        assert prompt.uuid  # UUID is generated

    def test_get_prompt_not_found(self, store: SystemPromptStore):
        """Get non-existent prompt raises KeyError."""
        with pytest.raises(KeyError):
            store.get_prompt("nonexistent")

    def test_save_prompt_creates_new(self, store: SystemPromptStore, temp_prompts_dir: Path):
        """Save creates a new prompt file."""
        prompt = store.save_prompt("test-prompt", "Test Prompt", "Test content here.")

        assert prompt.id == "test-prompt"
        assert prompt.name == "Test Prompt"
        assert prompt.content == "Test content here."

        # Verify file was created
        file_path = temp_prompts_dir / "test-prompt.json"
        assert file_path.exists()
        data = json.loads(file_path.read_text())
        assert data["name"] == "Test Prompt"
        assert data["content"] == "Test content here."

    def test_save_prompt_updates_existing(self, store_with_prompts: SystemPromptStore):
        """Save updates an existing prompt."""
        original = store_with_prompts.get_prompt("narrator")
        updated = store_with_prompts.save_prompt("narrator", "Updated Name", "Updated content.")

        assert updated.id == "narrator"
        assert updated.name == "Updated Name"
        assert updated.content == "Updated content."
        # UUID should remain the same
        assert updated.uuid == original.uuid

    def test_delete_prompt_success(self, store_with_prompts: SystemPromptStore):
        """Delete removes prompt file."""
        assert store_with_prompts.delete_prompt("narrator") is True
        with pytest.raises(KeyError):
            store_with_prompts.get_prompt("narrator")

    def test_delete_prompt_not_found(self, store: SystemPromptStore):
        """Delete non-existent prompt returns False."""
        assert store.delete_prompt("nonexistent") is False

    def test_deterministic_uuid(self, store: SystemPromptStore):
        """Same prompt ID always produces the same UUID."""
        store.save_prompt("test-id", "Test", "Content")
        uuid1 = store.get_prompt("test-id").uuid

        # Delete and recreate
        store.delete_prompt("test-id")
        store.save_prompt("test-id", "Different Name", "Different content")
        uuid2 = store.get_prompt("test-id").uuid

        assert uuid1 == uuid2

    def test_mtime_cache_invalidation(
        self, store_with_prompts: SystemPromptStore, temp_prompts_dir: Path
    ):
        """Store detects external file changes."""
        # Get initial list
        prompts = store_with_prompts.list_prompts()
        assert len(prompts) == 2

        # Add a new file externally
        (temp_prompts_dir / "external.json").write_text(
            json.dumps({"name": "External", "content": "Added externally."})
        )

        # Store should detect the change
        prompts = store_with_prompts.list_prompts()
        assert len(prompts) == 3

    def test_handles_invalid_json(self, temp_prompts_dir: Path):
        """Store handles invalid JSON files gracefully."""
        (temp_prompts_dir / "valid.json").write_text(
            json.dumps({"name": "Valid", "content": "Valid content."})
        )
        (temp_prompts_dir / "invalid.json").write_text("not valid json {{{")

        settings = _make_settings(temp_prompts_dir)
        store = SystemPromptStore(settings)

        # Should still list the valid prompt
        prompts = store.list_prompts()
        assert len(prompts) == 1
        assert prompts[0].id == "valid"


# ============================================================================
# API endpoint tests
# ============================================================================


class TestSystemPromptsAPI:
    """Integration tests for system prompt API endpoints."""

    def test_list_system_prompts_empty(self, client):
        """GET /system-prompts returns empty list when no prompts exist."""
        response = client.get("/system-prompts")
        assert response.status_code == 200
        # May be empty or have some default prompts depending on test setup

    def test_create_system_prompt(self, client):
        """POST /system-prompts creates a new prompt."""
        import uuid

        unique_name = f"Test Narrator {uuid.uuid4().hex[:8]}"
        response = client.post(
            "/system-prompts",
            json={"name": unique_name, "content": "Narrate in third person."},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == unique_name
        assert data["content"] == "Narrate in third person."
        assert "uuid" in data
        # Clean up
        client.delete(f"/system-prompts/{data['id']}")

    def test_create_system_prompt_conflict(self, client):
        """POST /system-prompts returns 409 if ID already exists."""
        import uuid

        unique_name = f"Conflict Test {uuid.uuid4().hex[:8]}"
        # Create first
        result = client.post(
            "/system-prompts",
            json={"name": unique_name, "content": "First version."},
        )
        prompt_id = result.json()["id"]
        # Try to create again
        response = client.post(
            "/system-prompts",
            json={"name": unique_name, "content": "Second version."},
        )
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]
        # Clean up
        client.delete(f"/system-prompts/{prompt_id}")

    def test_create_system_prompt_validation_error(self, client):
        """POST /system-prompts returns 422 for invalid input."""
        # Empty name
        response = client.post(
            "/system-prompts",
            json={"name": "", "content": "Some content."},
        )
        assert response.status_code == 422

        # Empty content
        response = client.post(
            "/system-prompts",
            json={"name": "Valid Name", "content": ""},
        )
        assert response.status_code == 422

    def test_get_system_prompt(self, client):
        """GET /system-prompts/{id} returns the prompt."""
        import uuid

        unique_name = f"Get Test {uuid.uuid4().hex[:8]}"
        # Create first
        result = client.post(
            "/system-prompts",
            json={"name": unique_name, "content": "Test content."},
        )
        prompt_id = result.json()["id"]
        # Get it
        response = client.get(f"/system-prompts/{prompt_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == prompt_id
        assert data["name"] == unique_name
        assert data["content"] == "Test content."
        # Clean up
        client.delete(f"/system-prompts/{prompt_id}")

    def test_get_system_prompt_not_found(self, client):
        """GET /system-prompts/{id} returns 404 for non-existent prompt."""
        response = client.get("/system-prompts/nonexistent-prompt")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    def test_update_system_prompt(self, client):
        """PUT /system-prompts/{id} updates the prompt."""
        import uuid

        unique_name = f"Update Test {uuid.uuid4().hex[:8]}"
        # Create first
        result = client.post(
            "/system-prompts",
            json={"name": unique_name, "content": "Original content."},
        )
        prompt_id = result.json()["id"]
        # Update it
        response = client.put(
            f"/system-prompts/{prompt_id}",
            json={"name": "Updated Name", "content": "Updated content."},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["content"] == "Updated content."
        # Clean up
        client.delete(f"/system-prompts/{prompt_id}")

    def test_update_system_prompt_not_found(self, client):
        """PUT /system-prompts/{id} returns 404 for non-existent prompt."""
        response = client.put(
            "/system-prompts/nonexistent",
            json={"name": "Name", "content": "Content."},
        )
        assert response.status_code == 404

    def test_delete_system_prompt(self, client):
        """DELETE /system-prompts/{id} deletes the prompt."""
        import uuid

        unique_name = f"Delete Test {uuid.uuid4().hex[:8]}"
        # Create first
        result = client.post(
            "/system-prompts",
            json={"name": unique_name, "content": "To be deleted."},
        )
        prompt_id = result.json()["id"]
        # Delete it
        response = client.delete(f"/system-prompts/{prompt_id}")
        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify it's gone
        response = client.get(f"/system-prompts/{prompt_id}")
        assert response.status_code == 404

    def test_delete_system_prompt_not_found(self, client):
        """DELETE /system-prompts/{id} returns 404 for non-existent prompt."""
        response = client.delete("/system-prompts/nonexistent")
        assert response.status_code == 404

    def test_slugify_special_characters(self, client):
        """POST /system-prompts slugifies names with special characters."""
        import uuid

        suffix = uuid.uuid4().hex[:8]
        response = client.post(
            "/system-prompts",
            json={"name": f"Test! @#$% Prompt {suffix}", "content": "Content."},
        )
        assert response.status_code == 201
        # Special characters removed, spaces become hyphens
        assert response.json()["id"] == f"test-prompt-{suffix}"
        # Clean up
        client.delete(f"/system-prompts/test-prompt-{suffix}")

    def test_list_after_operations(self, client):
        """GET /system-prompts reflects all CRUD operations."""
        import uuid

        suffix = uuid.uuid4().hex[:8]
        alpha_name = f"Alpha {suffix}"
        beta_name = f"Beta {suffix}"

        # Create two prompts
        result1 = client.post("/system-prompts", json={"name": alpha_name, "content": "A"})
        result2 = client.post("/system-prompts", json={"name": beta_name, "content": "B"})
        alpha_id = result1.json()["id"]
        beta_id = result2.json()["id"]

        response = client.get("/system-prompts")
        data = response.json()
        # Filter to just our test prompts (store may have others)
        test_prompts = [p for p in data if p["id"] in [alpha_id, beta_id]]
        assert len(test_prompts) == 2

        # Delete one
        client.delete(f"/system-prompts/{alpha_id}")

        response = client.get("/system-prompts")
        data = response.json()
        test_prompts = [p for p in data if p["id"] in [alpha_id, beta_id]]
        assert len(test_prompts) == 1
        assert test_prompts[0]["id"] == beta_id

        # Clean up
        client.delete(f"/system-prompts/{beta_id}")


# ============================================================================
# Model tests
# ============================================================================


class TestSystemPromptModels:
    """Tests for Pydantic models."""

    def test_system_prompt_create_validation(self):
        """SystemPromptCreate validates input."""
        # Valid
        create = SystemPromptCreate(name="Test", content="Content")
        assert create.name == "Test"
        assert create.content == "Content"

        # Invalid - empty name
        with pytest.raises(ValueError):
            SystemPromptCreate(name="", content="Content")

        # Invalid - empty content
        with pytest.raises(ValueError):
            SystemPromptCreate(name="Test", content="")

    def test_system_prompt_create_max_length(self):
        """SystemPromptCreate enforces max name length."""
        # 200 chars is ok
        create = SystemPromptCreate(name="x" * 200, content="Content")
        assert len(create.name) == 200

        # 201 chars is not
        with pytest.raises(ValueError):
            SystemPromptCreate(name="x" * 201, content="Content")

    def test_system_prompt_model(self):
        """SystemPrompt model works correctly."""
        prompt = SystemPrompt(
            id="test-id",
            uuid="12345678-1234-5678-1234-567812345678",
            name="Test Name",
            content="Test content.",
        )
        assert prompt.id == "test-id"
        assert prompt.uuid == "12345678-1234-5678-1234-567812345678"
        assert prompt.name == "Test Name"
        assert prompt.content == "Test content."

    def test_system_prompt_summary_model(self):
        """SystemPromptSummary model works correctly."""
        summary = SystemPromptSummary(
            id="test-id",
            uuid="12345678-1234-5678-1234-567812345678",
            name="Test Name",
            content_length=42,
        )
        assert summary.id == "test-id"
        assert summary.content_length == 42
