"""File-based system prompt store for reusable custom system prompts.

Manages JSON files in ``RPBOT_SYSTEM_PROMPTS_DIR`` (default ~/rpbot/system-prompts).
Each file stores a named, reusable system prompt that can be injected into
character chat conversations via the ``extra_system_prompt`` request field.

File format::

    {
        "name": "Strict Narrator",
        "content": "You must always respond in third person narrative style."
    }
"""

import json
import logging
import uuid
from pathlib import Path

from pydantic import BaseModel, Field

from rpbot.config import Settings

logger = logging.getLogger("rpbot.systemprompts")
user_logger = logging.getLogger("rpbot.user")

_SYSTEM_PROMPT_UUID_NAMESPACE = uuid.UUID("d4e5f6a7-b8c9-4d01-e2f3-4a5b6c7d8e9f")


class SystemPrompt(BaseModel):
    """A reusable system prompt."""

    id: str
    uuid: str
    name: str
    content: str


class SystemPromptSummary(BaseModel):
    """Lightweight system prompt info for list responses."""

    id: str
    uuid: str
    name: str
    content_length: int


class SystemPromptCreate(BaseModel):
    """Request body for creating/updating a system prompt."""

    name: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1)


class SystemPromptStore:
    """File-based system prompt store with mtime-based cache invalidation.

    Args:
        settings: Application settings (reads ``system_prompts_dir``).
    """

    def __init__(self, settings: Settings) -> None:
        self._dir = Path(settings.system_prompts_dir).expanduser()
        self._dir.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, Path] = {}
        self._id_to_uuid: dict[str, str] = {}
        self._uuid_to_id: dict[str, str] = {}
        self._dir_mtime: float = 0.0
        self._file_count: int = 0
        self._scan()

    @property
    def directory(self) -> Path:
        """The system prompts directory path."""
        return self._dir

    def _scan(self) -> None:
        """Scan the directory and rebuild the index."""
        index: dict[str, Path] = {}
        for path in self._dir.glob("*.json"):
            if path.is_file():
                index[path.stem] = path

        self._index = index

        uuid_to_id: dict[str, str] = {}
        id_to_uuid: dict[str, str] = {}
        for prompt_id in index:
            uid = str(uuid.uuid5(_SYSTEM_PROMPT_UUID_NAMESPACE, prompt_id))
            uuid_to_id[uid] = prompt_id
            id_to_uuid[prompt_id] = uid

        self._uuid_to_id = uuid_to_id
        self._id_to_uuid = id_to_uuid

        if self._dir.exists():
            self._dir_mtime = self._dir.stat().st_mtime
        self._file_count = len(index)

    def _needs_rescan(self) -> bool:
        """Check if the directory has changed since the last scan."""
        if not self._dir.exists():
            return self._file_count > 0
        current_mtime = self._dir.stat().st_mtime
        if current_mtime != self._dir_mtime:
            return True
        current_count = sum(1 for _ in self._dir.glob("*.json"))
        return current_count != self._file_count

    def _ensure_fresh(self) -> None:
        """Re-scan the directory if it has changed."""
        if self._needs_rescan():
            self._scan()

    def list_prompts(self) -> list[SystemPromptSummary]:
        """List all available system prompts."""
        self._ensure_fresh()
        summaries: list[SystemPromptSummary] = []
        for prompt_id, path in self._index.items():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                summaries.append(
                    SystemPromptSummary(
                        id=prompt_id,
                        uuid=self._id_to_uuid[prompt_id],
                        name=data.get("name", prompt_id),
                        content_length=len(data.get("content", "")),
                    )
                )
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Failed to read system prompt %s: %s", prompt_id, exc)
        return sorted(summaries, key=lambda s: s.name.lower())

    def get_prompt(self, prompt_id: str) -> SystemPrompt:
        """Get a system prompt by ID.

        Raises:
            KeyError: If no prompt with that ID exists.
        """
        self._ensure_fresh()
        if prompt_id not in self._index:
            raise KeyError(prompt_id)

        path = self._index[prompt_id]
        data = json.loads(path.read_text(encoding="utf-8"))
        return SystemPrompt(
            id=prompt_id,
            uuid=self._id_to_uuid[prompt_id],
            name=data.get("name", prompt_id),
            content=data.get("content", ""),
        )

    def save_prompt(self, prompt_id: str, name: str, content: str) -> SystemPrompt:
        """Create or update a system prompt.

        Args:
            prompt_id: The prompt ID (becomes the filename stem).
            name: Display name for the prompt.
            content: The system prompt text.

        Returns:
            The saved SystemPrompt.
        """
        data = {"name": name, "content": content}
        path = self._dir / f"{prompt_id}.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        self._scan()
        logger.info("Saved system prompt: id=%s, name=%s", prompt_id, name)
        user_logger.info("System prompt saved: id=%s, name=%s", prompt_id, name)
        return self.get_prompt(prompt_id)

    def delete_prompt(self, prompt_id: str) -> bool:
        """Delete a system prompt.

        Returns:
            True if the prompt existed and was deleted.
        """
        self._ensure_fresh()
        if prompt_id not in self._index:
            return False
        path = self._index[prompt_id]
        path.unlink()
        self._scan()
        logger.info("Deleted system prompt: id=%s", prompt_id)
        user_logger.info("System prompt deleted: id=%s", prompt_id)
        return True
