"""Tests for the WorldInfoScanner (keyword matching, activation logic)."""

from rpbot.prompt.models import CharacterBook, WorldInfoEntry
from rpbot.prompt.worldinfo import WorldInfoScanner


def _entry(
    keys: list[str] | None = None,
    content: str = "lore",
    *,
    enabled: bool = True,
    constant: bool = False,
    selective: bool = False,
    secondary_keys: list[str] | None = None,
    case_sensitive: bool = False,
    position: str = "before_char",
    priority: int = 10,
    insertion_order: int = 0,
) -> WorldInfoEntry:
    return WorldInfoEntry(
        keys=keys or [],
        content=content,
        enabled=enabled,
        constant=constant,
        selective=selective,
        secondary_keys=secondary_keys or [],
        case_sensitive=case_sensitive,
        position=position,
        priority=priority,
        insertion_order=insertion_order,
    )


def _book(*entries: WorldInfoEntry, scan_depth: int = 10) -> CharacterBook:
    return CharacterBook(entries=list(entries), scan_depth=scan_depth)


class TestBasicMatching:
    def test_keyword_match_activates_entry(self):
        book = _book(_entry(keys=["dragon"], content="Dragons exist"))
        scanner = WorldInfoScanner(book)
        before, _after = scanner.scan(["I see a dragon"])
        assert len(before) == 1
        assert before[0].content == "Dragons exist"

    def test_no_match_returns_empty(self):
        book = _book(_entry(keys=["dragon"]))
        scanner = WorldInfoScanner(book)
        before, after = scanner.scan(["Hello world"])
        assert before == []
        assert after == []

    def test_case_insensitive_by_default(self):
        book = _book(_entry(keys=["Dragon"]))
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["a dragon appears"])
        assert len(before) == 1

    def test_case_sensitive_matching(self):
        book = _book(_entry(keys=["Dragon"], case_sensitive=True))
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["a dragon appears"])
        assert before == []

        before, _ = scanner.scan(["a Dragon appears"])
        assert len(before) == 1


class TestConstantEntries:
    def test_constant_always_activates(self):
        book = _book(_entry(constant=True, content="Always here"))
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["anything"])
        assert len(before) == 1

    def test_constant_ignores_keywords(self):
        book = _book(_entry(keys=["xyz"], constant=True, content="Always"))
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["no keywords here"])
        assert len(before) == 1


class TestSelectiveEntries:
    def test_selective_requires_secondary_key(self):
        book = _book(
            _entry(
                keys=["dragon"],
                selective=True,
                secondary_keys=["fire"],
            )
        )
        scanner = WorldInfoScanner(book)

        # Primary match only — should not activate
        before, _ = scanner.scan(["a dragon appears"])
        assert before == []

        # Both primary and secondary — should activate
        before, _ = scanner.scan(["a dragon breathes fire"])
        assert len(before) == 1

    def test_selective_without_secondary_keys_activates_on_primary(self):
        book = _book(
            _entry(
                keys=["dragon"],
                selective=True,
                secondary_keys=[],
            )
        )
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["a dragon appears"])
        assert len(before) == 1


class TestDisabledEntries:
    def test_disabled_entries_skipped(self):
        book = _book(_entry(keys=["dragon"], enabled=False))
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["a dragon appears"])
        assert before == []


class TestPositionGrouping:
    def test_entries_grouped_by_position(self):
        book = _book(
            _entry(keys=["dragon"], position="before_char", content="before"),
            _entry(keys=["dragon"], position="after_char", content="after"),
        )
        scanner = WorldInfoScanner(book)
        before, after = scanner.scan(["dragon"])
        assert len(before) == 1
        assert before[0].content == "before"
        assert len(after) == 1
        assert after[0].content == "after"


class TestSorting:
    def test_sorted_by_priority_desc_then_insertion_order_asc(self):
        book = _book(
            _entry(keys=["x"], content="low-prio-first", priority=5, insertion_order=0),
            _entry(keys=["x"], content="high-prio", priority=20, insertion_order=1),
            _entry(keys=["x"], content="mid-prio-second", priority=10, insertion_order=2),
            _entry(keys=["x"], content="mid-prio-first", priority=10, insertion_order=0),
        )
        scanner = WorldInfoScanner(book)
        before, _ = scanner.scan(["x"])
        contents = [e.content for e in before]
        assert contents == [
            "high-prio",
            "mid-prio-first",
            "mid-prio-second",
            "low-prio-first",
        ]


class TestScanDepth:
    def test_scan_depth_limits_messages(self):
        book = _book(
            _entry(keys=["ancient"], content="old lore"),
            scan_depth=1,
        )
        scanner = WorldInfoScanner(book)
        # "ancient" is only in the first message, scan_depth=1 only checks last
        before, _ = scanner.scan(["ancient history", "recent news"])
        assert before == []

        before, _ = scanner.scan(["recent news", "ancient tales"])
        assert len(before) == 1

    def test_scan_depth_override(self):
        book = _book(
            _entry(keys=["ancient"], content="old lore"),
            scan_depth=1,
        )
        scanner = WorldInfoScanner(book)
        # Override to scan all messages
        before, _ = scanner.scan(["ancient history", "recent news"], scan_depth=10)
        assert len(before) == 1


class TestNoBook:
    def test_no_book_returns_empty(self):
        scanner = WorldInfoScanner(None)
        before, after = scanner.scan(["anything"])
        assert before == []
        assert after == []
