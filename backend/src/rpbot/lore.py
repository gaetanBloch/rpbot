"""File-based lorebook store with SillyTavern format support.

Loads standalone lorebook/world info files from disk in SillyTavern's native
JSON format.  Each file represents one lorebook containing multiple entries.

The store scans ``RPBOT_LORE_DIR`` (default ``~/rpbot/lore``) for ``.json``
files and uses mtime-based cache invalidation — the same pattern as
:class:`~rpbot.characters.CharacterStore`.

Each lorebook is assigned a deterministic UUID via ``uuid5(namespace,
lore_id)`` — the same filename stem always produces the same UUID across
restarts.

SillyTavern uses a different schema for world info entries than RPBot's
internal :class:`~rpbot.prompt.models.WorldInfoEntry`.  This module provides
converter functions to bridge the two representations.
"""

import json
import logging
import uuid
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from rpbot.config import Settings
from rpbot.prompt.models import WorldInfoEntry

logger = logging.getLogger("rpbot.lore")
user_logger = logging.getLogger("rpbot.user")

# Namespace UUID for deterministic lorebook UUID generation (uuid5).
_LORE_UUID_NAMESPACE = uuid.UUID("b4e2c3d5-a6f7-4e89-b0c1-2d3e4f5a6b7c")

# SillyTavern position int → RPBot position string mapping.
_ST_POSITION_MAP: dict[int, str] = {
    0: "before_char",
    1: "after_char",
}


def _generate_lore_uuid(lore_id: str) -> str:
    """Generate a deterministic UUID for a lorebook ID."""
    return str(uuid.uuid5(_LORE_UUID_NAMESPACE, lore_id))


# ---------------------------------------------------------------------------
# SillyTavern-native models
# ---------------------------------------------------------------------------


class LoreEntry(BaseModel):
    """A single world info entry in SillyTavern's native format.

    Field names match the ST schema exactly so lorebook files can be loaded
    without transformation.
    """

    model_config = {"extra": "allow", "populate_by_name": True}

    uid: int = 0
    key: list[str] = Field(default_factory=list)
    keysecondary: list[str] = Field(default_factory=list)
    comment: str = ""
    content: str = ""
    constant: bool = False
    selective: bool = False
    order: int = 100
    position: int = 0
    disable: bool = False
    depth: int = 4
    exclude_recursion: bool = Field(default=False, alias="excludeRecursion")
    prevent_recursion: bool = Field(default=False, alias="preventRecursion")
    delay_until_recursion: bool = Field(default=False, alias="delayUntilRecursion")
    probability: int = 100
    use_probability: bool = Field(default=True, alias="useProbability")
    group: str = ""
    group_override: bool = Field(default=False, alias="groupOverride")
    group_weight: int = Field(default=100, alias="groupWeight")
    scan_depth: int | None = Field(default=None, alias="scanDepth")
    case_sensitive: bool = Field(default=False, alias="caseSensitive")
    match_whole_words: bool | None = Field(default=None, alias="matchWholeWords")
    automation_id: str = Field(default="", alias="automationId")
    role: int | None = None
    vectorized: bool = False
    display_index: int = Field(default=0, alias="displayIndex")
    extensions: dict[str, Any] = Field(default_factory=dict)


class LoreBook(BaseModel):
    """A complete lorebook in SillyTavern's native format.

    The ``entries`` dict is keyed by string UID (ST convention).
    """

    model_config = {"extra": "allow"}

    entries: dict[str, LoreEntry] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# API response models
# ---------------------------------------------------------------------------


class LoreSummary(BaseModel):
    """Lightweight lorebook info for list responses."""

    id: str
    uuid: str
    name: str
    entry_count: int


class LoreDetail(BaseModel):
    """Full lorebook data for detail responses."""

    id: str
    uuid: str
    name: str
    entries: dict[str, LoreEntry]


# ---------------------------------------------------------------------------
# ST ↔ RPBot converters
# ---------------------------------------------------------------------------


def lore_entry_to_world_info(entry: LoreEntry) -> WorldInfoEntry:
    """Convert a SillyTavern :class:`LoreEntry` to an RPBot :class:`WorldInfoEntry`.

    Maps ST field names and value conventions to the RPBot prompt pipeline's
    internal model:

    - ``key`` → ``keys``
    - ``keysecondary`` → ``secondary_keys``
    - ``disable`` → ``enabled`` (inverted)
    - ``order`` → ``insertion_order``
    - ``position`` (int 0/1) → ``position`` (str "before_char"/"after_char")
    - ``caseSensitive`` → ``case_sensitive``
    """
    return WorldInfoEntry(
        keys=entry.key,
        secondary_keys=entry.keysecondary,
        content=entry.content,
        enabled=not entry.disable,
        insertion_order=entry.order,
        case_sensitive=entry.case_sensitive,
        selective=entry.selective,
        constant=entry.constant,
        position=_ST_POSITION_MAP.get(entry.position, "before_char"),
        priority=entry.order,
    )


def lorebook_to_world_info_entries(book: LoreBook) -> list[WorldInfoEntry]:
    """Convert all entries in a :class:`LoreBook` to RPBot :class:`WorldInfoEntry` list."""
    return [lore_entry_to_world_info(entry) for entry in book.entries.values()]


# ---------------------------------------------------------------------------
# LoreStore
# ---------------------------------------------------------------------------


class LoreStore:
    """File-based lorebook store with mtime-based cache invalidation.

    Scans a directory for JSON lorebook files.  Provides list, get, save,
    and delete operations used by the API endpoints.

    Args:
        settings: Application settings (reads ``lore_dir``).
    """

    def __init__(self, settings: Settings) -> None:
        self._dir = Path(settings.lore_dir).expanduser()
        self._dir.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, Path] = {}  # lore_id → file path
        self._uuid_to_id: dict[str, str] = {}  # UUID string → lore_id
        self._id_to_uuid: dict[str, str] = {}  # lore_id → UUID string
        self._dir_mtime: float = 0.0
        self._file_count: int = 0
        self._scan()

    @property
    def directory(self) -> Path:
        """The lorebooks directory path."""
        return self._dir

    def _scan(self) -> None:
        """Scan the lore directory and rebuild the index."""
        index: dict[str, Path] = {}

        for path in self._dir.glob("*.json"):
            if not path.is_file():
                continue
            lore_id = path.stem
            index[lore_id] = path

        self._index = index

        # Rebuild UUID maps.
        uuid_to_id: dict[str, str] = {}
        id_to_uuid: dict[str, str] = {}
        for lore_id in index:
            lore_uuid = _generate_lore_uuid(lore_id)
            uuid_to_id[lore_uuid] = lore_id
            id_to_uuid[lore_id] = lore_uuid
        self._uuid_to_id = uuid_to_id
        self._id_to_uuid = id_to_uuid

        self._dir_mtime = self._dir.stat().st_mtime if self._dir.exists() else 0.0
        self._file_count = len(index)
        logger.debug("Scanned %s: %d lorebook(s) found", self._dir, len(index))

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
            logger.debug("Lore directory changed, re-scanning")
            self._scan()

    def _load_book(self, path: Path) -> LoreBook:
        """Parse a lorebook JSON file into a LoreBook model."""
        raw = json.loads(path.read_text(encoding="utf-8"))
        return LoreBook.model_validate(raw)

    def list_lorebooks(self) -> list[LoreSummary]:
        """List all available lorebooks.

        Returns:
            A list of :class:`LoreSummary` sorted alphabetically by name.
        """
        self._ensure_fresh()
        summaries: list[LoreSummary] = []

        for lore_id, path in sorted(self._index.items()):
            try:
                book = self._load_book(path)
                summaries.append(
                    LoreSummary(
                        id=lore_id,
                        uuid=self._id_to_uuid[lore_id],
                        name=lore_id,
                        entry_count=len(book.entries),
                    )
                )
            except Exception as exc:
                logger.warning("Skipping unparseable lorebook %s: %s", path.name, exc)

        logger.info("Listed %d lorebook(s)", len(summaries))
        return summaries

    def get_lorebook(self, lore_id: str) -> LoreDetail:
        """Load a specific lorebook by ID.

        Args:
            lore_id: The lorebook ID (filename stem).

        Returns:
            A :class:`LoreDetail` with all entries.

        Raises:
            KeyError: If no lorebook with that ID exists.
            ValueError: If the lorebook file cannot be parsed.
        """
        self._ensure_fresh()

        if lore_id not in self._index:
            raise KeyError(lore_id)

        path = self._index[lore_id]
        try:
            book = self._load_book(path)
        except Exception as exc:
            raise ValueError(f"Failed to parse lorebook '{lore_id}': {exc}") from exc

        return LoreDetail(
            id=lore_id,
            uuid=self._id_to_uuid[lore_id],
            name=lore_id,
            entries=book.entries,
        )

    def get_world_info_entries(self, lore_id: str) -> list[WorldInfoEntry]:
        """Load a lorebook and convert its entries to RPBot WorldInfoEntry list.

        This is the primary method used by the prompt pipeline integration.

        Args:
            lore_id: The lorebook ID (filename stem).

        Returns:
            A list of :class:`WorldInfoEntry` ready for the prompt pipeline.

        Raises:
            KeyError: If no lorebook with that ID exists.
        """
        self._ensure_fresh()

        if lore_id not in self._index:
            raise KeyError(lore_id)

        path = self._index[lore_id]
        book = self._load_book(path)
        entries = lorebook_to_world_info_entries(book)
        user_logger.info(
            "Lore entries loaded: id=%s, entries=%d",
            lore_id,
            len(entries),
        )
        return entries

    def save_lorebook(self, filename: str, content: bytes) -> str:
        """Save an uploaded lorebook file to the lore directory.

        Validates the file is a parseable lorebook before writing.

        Args:
            filename: Original filename (must end in ``.json``).
            content: Raw file bytes (JSON).

        Returns:
            The lorebook ID (filename stem).

        Raises:
            ValueError: If the file format is unsupported or the content
                is not a valid lorebook.
        """
        suffix = Path(filename).suffix.lower()
        if suffix != ".json":
            raise ValueError(f"Unsupported file format: {suffix}. Expected .json")

        # Validate JSON is a parseable lorebook
        try:
            raw = json.loads(content)
            LoreBook.model_validate(raw)
        except (json.JSONDecodeError, Exception) as exc:
            raise ValueError(f"Invalid lorebook file: {exc}") from exc

        dest = self._dir / filename
        tmp = self._dir / f".tmp_{filename}"
        try:
            tmp.write_bytes(content)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise

        tmp.rename(dest)
        lore_id = dest.stem

        # Update index and UUID maps
        self._index[lore_id] = dest
        lore_uuid = _generate_lore_uuid(lore_id)
        self._uuid_to_id[lore_uuid] = lore_id
        self._id_to_uuid[lore_id] = lore_uuid
        logger.info("Saved lorebook: %s (%s)", lore_id, filename)
        return lore_id

    def delete_lorebook(self, lore_id: str) -> bool:
        """Delete a lorebook file from disk.

        Args:
            lore_id: The lorebook ID (filename stem).

        Returns:
            True if the lorebook was deleted, False if it didn't exist.
        """
        self._ensure_fresh()

        if lore_id not in self._index:
            return False

        path = self._index[lore_id]
        path.unlink(missing_ok=True)

        # Remove from index and UUID maps
        del self._index[lore_id]
        lore_uuid = self._id_to_uuid.pop(lore_id, None)
        if lore_uuid:
            self._uuid_to_id.pop(lore_uuid, None)

        logger.info("Deleted lorebook: %s", lore_id)
        return True

    def replace_lorebook(self, lore_id: str, content: bytes) -> str:
        """Replace an existing lorebook's content.

        Args:
            lore_id: The lorebook ID (filename stem).
            content: New raw file bytes (JSON).

        Returns:
            The lorebook ID.

        Raises:
            KeyError: If no lorebook with that ID exists.
            ValueError: If the content is not a valid lorebook.
        """
        self._ensure_fresh()

        if lore_id not in self._index:
            raise KeyError(lore_id)

        # Validate
        try:
            raw = json.loads(content)
            LoreBook.model_validate(raw)
        except (json.JSONDecodeError, Exception) as exc:
            raise ValueError(f"Invalid lorebook file: {exc}") from exc

        path = self._index[lore_id]
        tmp = path.with_name(f".tmp_{path.name}")
        try:
            tmp.write_bytes(content)
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
        tmp.rename(path)

        logger.info("Replaced lorebook: %s", lore_id)
        return lore_id

    def collect_extra_entries(
        self,
        chat_request,
        settings=None,
        character_card=None,
    ) -> list[WorldInfoEntry]:
        """Collect world info entries from all lore scopes (deduplicated).

        Scopes (in order, deduplicated):
        1. Global lore (``RPBOT_GLOBAL_LORE`` setting)
        2. Character-bound lore (``data.extensions.world`` + ``extra_lore``)
        3. Per-request lore (``lore_ids`` field on the chat request body)

        Args:
            chat_request: The ChatRequest with optional ``lore_ids``.
            settings: Application settings (reads ``global_lore``).
            character_card: Optional CharacterCard for character-bound lore.

        Returns:
            A merged, deduplicated list of :class:`WorldInfoEntry`.
        """
        seen: set[str] = set()
        ordered_ids: list[str] = []

        def _add(lore_id: str) -> None:
            if lore_id and lore_id not in seen:
                seen.add(lore_id)
                ordered_ids.append(lore_id)

        # 1. Global lore
        if settings and settings.global_lore:
            for lid in settings.global_lore.split(","):
                _add(lid.strip())

        # 2. Character-bound lore
        if character_card is not None:
            card_v2 = character_card.as_v2()
            extensions = card_v2.extensions or {}
            world = extensions.get("world")
            if isinstance(world, str) and world:
                _add(world)
            extra_lore = extensions.get("extra_lore")
            if isinstance(extra_lore, list):
                for lid in extra_lore:
                    if isinstance(lid, str):
                        _add(lid)

        # 3. Per-request lore
        if chat_request.lore_ids:
            for lid in chat_request.lore_ids:
                _add(lid)

        entries: list[WorldInfoEntry] = []
        for lore_id in ordered_ids:
            try:
                entries.extend(self.get_world_info_entries(lore_id))
            except KeyError:
                logger.warning("Lorebook '%s' not found, skipping", lore_id)

        return entries

    def resolve_uuid(self, uuid_str: str) -> str:
        """Resolve a lorebook UUID to its lore ID.

        Args:
            uuid_str: The UUID string to resolve.

        Returns:
            The lore ID corresponding to the UUID.

        Raises:
            KeyError: If no lorebook with that UUID exists.
        """
        self._ensure_fresh()
        if uuid_str not in self._uuid_to_id:
            raise KeyError(uuid_str)
        return self._uuid_to_id[uuid_str]

    def get_uuid(self, lore_id: str) -> str:
        """Get the UUID for a lorebook ID.

        Args:
            lore_id: The lorebook ID (filename stem).

        Returns:
            The UUID string for the lorebook.

        Raises:
            KeyError: If no lorebook with that ID exists.
        """
        self._ensure_fresh()
        if lore_id not in self._id_to_uuid:
            raise KeyError(lore_id)
        return self._id_to_uuid[lore_id]
