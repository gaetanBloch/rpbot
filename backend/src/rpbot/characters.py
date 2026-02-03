"""File-based character store with deterministic UUID identification.

Loads SillyTavern-compatible character cards from PNG and JSON files on disk.
Characters are discovered by scanning a configurable directory
(``RPBOT_CHARACTERS_DIR``, default ``~/rpbot/characters``).

Each character is assigned a deterministic UUID via ``uuid5(namespace,
character_id)`` — the same filename stem always produces the same UUID
across restarts.  UUID maps are rebuilt on every directory scan.

The store uses a lightweight mtime-based cache: it re-scans the directory
only when file modifications are detected.  Character files are small
(typically < 100 KB including embedded avatars), so parsing is fast.

Supported file formats:

- **PNG** — character card JSON embedded in a ``tEXt`` chunk (``chara`` or
  ``ccv3``), with the avatar image in the PNG itself.
- **JSON** — standalone SillyTavern character card files.

On ID collision (same filename stem with different extensions), PNG takes
precedence over JSON since it includes the avatar image.
"""

import logging
import uuid
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from rpbot.cardparser import read_character_file
from rpbot.config import Settings
from rpbot.prompt.models import CharacterCard

logger = logging.getLogger("rpbot.characters")
user_logger = logging.getLogger("rpbot.user")

# File extensions the store recognizes, in priority order.
_SUPPORTED_EXTENSIONS = (".png", ".json")

# Namespace UUID for deterministic character UUID generation (uuid5).
# Same character_id always produces the same UUID across restarts.
_CHARACTER_UUID_NAMESPACE = uuid.UUID("a3f1b2c4-d5e6-4f78-9a0b-1c2d3e4f5a6b")


def _generate_character_uuid(character_id: str) -> str:
    """Generate a deterministic UUID for a character ID."""
    return str(uuid.uuid5(_CHARACTER_UUID_NAMESPACE, character_id))


class CharacterSummary(BaseModel):
    """Lightweight character info for list responses."""

    id: str
    uuid: str
    name: str
    filename: str
    file_format: Literal["png", "json"]
    tags: list[str] = Field(default_factory=list)
    creator: str = ""


class CharacterDetail(BaseModel):
    """Full character data for detail responses."""

    id: str
    uuid: str
    filename: str
    file_format: Literal["png", "json"]
    spec: str
    spec_version: str
    data: dict[str, Any]


class CharacterStore:
    """File-based character store with mtime-based cache invalidation.

    Scans a directory for PNG and JSON character card files.  Provides
    list, get, and save operations used by the API endpoints.

    Args:
        settings: Application settings (reads ``characters_dir``).
    """

    def __init__(self, settings: Settings) -> None:
        self._dir = Path(settings.characters_dir).expanduser()
        self._dir.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, Path] = {}  # character_id → file path
        self._uuid_to_id: dict[str, str] = {}  # UUID string → character_id
        self._id_to_uuid: dict[str, str] = {}  # character_id → UUID string
        self._dir_mtime: float = 0.0
        self._file_count: int = 0
        self._scan()

    @property
    def directory(self) -> Path:
        """The characters directory path."""
        return self._dir

    def _scan(self) -> None:
        """Scan the characters directory and rebuild the index."""
        index: dict[str, Path] = {}

        for ext in _SUPPORTED_EXTENSIONS:
            for path in self._dir.glob(f"*{ext}"):
                if not path.is_file():
                    continue
                character_id = path.stem
                if character_id in index:
                    logger.warning(
                        "Character ID collision: %s (keeping %s, ignoring %s)",
                        character_id,
                        index[character_id].name,
                        path.name,
                    )
                    continue
                index[character_id] = path

        self._index = index

        # Rebuild UUID maps from the index.
        uuid_to_id: dict[str, str] = {}
        id_to_uuid: dict[str, str] = {}
        for character_id in index:
            char_uuid = _generate_character_uuid(character_id)
            uuid_to_id[char_uuid] = character_id
            id_to_uuid[character_id] = char_uuid
        self._uuid_to_id = uuid_to_id
        self._id_to_uuid = id_to_uuid

        self._dir_mtime = self._dir.stat().st_mtime if self._dir.exists() else 0.0
        self._file_count = len(index)
        logger.debug("Scanned %s: %d character(s) found", self._dir, len(index))

    def _needs_rescan(self) -> bool:
        """Check if the directory has changed since the last scan."""
        if not self._dir.exists():
            return self._file_count > 0
        current_mtime = self._dir.stat().st_mtime
        if current_mtime != self._dir_mtime:
            return True
        # Quick count check — catches additions/deletions that don't
        # always update dir mtime on all platforms.
        current_count = sum(1 for ext in _SUPPORTED_EXTENSIONS for _ in self._dir.glob(f"*{ext}"))
        return current_count != self._file_count

    def _ensure_fresh(self) -> None:
        """Re-scan the directory if it has changed."""
        if self._needs_rescan():
            logger.debug("Characters directory changed, re-scanning")
            self._scan()

    def list_characters(self) -> list[CharacterSummary]:
        """List all available characters.

        Re-scans the directory if changes are detected.  Parses each file
        to extract summary fields (name, tags, creator).

        Returns:
            A list of :class:`CharacterSummary` for each discovered character,
            sorted alphabetically by name.
        """
        self._ensure_fresh()
        summaries: list[CharacterSummary] = []

        for character_id, path in sorted(self._index.items()):
            try:
                card = read_character_file(path)
                card_v2 = card.as_v2()
                summaries.append(
                    CharacterSummary(
                        id=character_id,
                        uuid=self._id_to_uuid[character_id],
                        name=card_v2.name,
                        filename=path.name,
                        file_format="png" if path.suffix == ".png" else "json",
                        tags=card_v2.tags,
                        creator=card_v2.creator,
                    )
                )
            except (ValueError, Exception) as exc:
                logger.warning("Skipping unparseable character file %s: %s", path.name, exc)

        logger.info("Listed %d character(s)", len(summaries))
        user_logger.info("Listed characters: %s", [s.id for s in summaries])
        return summaries

    def get_character(self, character_id: str) -> CharacterDetail:
        """Load a specific character by ID.

        Args:
            character_id: The character ID (filename stem).

        Returns:
            A :class:`CharacterDetail` with the full card data.

        Raises:
            KeyError: If no character with that ID exists.
            ValueError: If the character file cannot be parsed.
        """
        self._ensure_fresh()

        if character_id not in self._index:
            raise KeyError(character_id)

        path = self._index[character_id]
        card = read_character_file(path)

        detail = CharacterDetail(
            id=character_id,
            uuid=self._id_to_uuid[character_id],
            filename=path.name,
            file_format="png" if path.suffix == ".png" else "json",
            spec=card.spec,
            spec_version=card.spec_version,
            data=card.data.model_dump(),
        )
        logger.info("Loaded character: %s (%s)", character_id, path.name)
        user_logger.info("Loaded character: %s (name=%s)", character_id, detail.data.get("name"))
        return detail

    def get_card(self, character_id: str) -> CharacterCard:
        """Load a character's card model for prompt pipeline use.

        Unlike :meth:`get_character` which returns an API response model,
        this returns the raw :class:`CharacterCard` suitable for passing
        directly to :func:`rpbot.prompt.build_prompt`.

        Args:
            character_id: The character ID (filename stem).

        Returns:
            A validated :class:`CharacterCard`.

        Raises:
            KeyError: If no character with that ID exists.
            ValueError: If the character file cannot be parsed.
        """
        self._ensure_fresh()

        if character_id not in self._index:
            raise KeyError(character_id)

        card = read_character_file(self._index[character_id])
        user_logger.info(
            "Loaded character card for prompt: %s (name=%s)", character_id, card.data.name
        )
        return card

    def save_character(self, filename: str, content: bytes) -> str:
        """Save an uploaded character file to the characters directory.

        Validates the file is a parseable character card before writing.
        The file is written atomically (write to temp, then rename).

        Args:
            filename: Original filename (used to determine format and ID).
            content: Raw file bytes (PNG or JSON).

        Returns:
            The character ID (filename stem) of the saved character.

        Raises:
            ValueError: If the file format is unsupported or the content
                is not a valid character card.
        """
        suffix = Path(filename).suffix.lower()
        if suffix not in _SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format: {suffix}. "
                f"Expected one of: {', '.join(_SUPPORTED_EXTENSIONS)}"
            )

        # Write to a temp file (preserving extension for validation),
        # validate, then rename to the final destination.
        dest = self._dir / filename
        tmp = self._dir / f".tmp_{filename}"
        try:
            tmp.write_bytes(content)
            # Validate the file is a parseable character card
            read_character_file(tmp)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise

        # Commit
        tmp.rename(dest)
        character_id = dest.stem

        # Update index and UUID maps
        self._index[character_id] = dest
        char_uuid = _generate_character_uuid(character_id)
        self._uuid_to_id[char_uuid] = character_id
        self._id_to_uuid[character_id] = char_uuid
        logger.info("Saved character: %s (%s)", character_id, filename)
        user_logger.info("Uploaded character: %s (filename=%s)", character_id, filename)
        return character_id

    def resolve_uuid(self, uuid_str: str) -> str:
        """Resolve a character UUID to its character ID (filename stem).

        Args:
            uuid_str: The UUID string to resolve.

        Returns:
            The character ID corresponding to the UUID.

        Raises:
            KeyError: If no character with that UUID exists.
        """
        self._ensure_fresh()
        if uuid_str not in self._uuid_to_id:
            raise KeyError(uuid_str)
        return self._uuid_to_id[uuid_str]

    def get_uuid(self, character_id: str) -> str:
        """Get the UUID for a character ID.

        Args:
            character_id: The character ID (filename stem).

        Returns:
            The UUID string for the character.

        Raises:
            KeyError: If no character with that ID exists.
        """
        self._ensure_fresh()
        if character_id not in self._id_to_uuid:
            raise KeyError(character_id)
        return self._id_to_uuid[character_id]
