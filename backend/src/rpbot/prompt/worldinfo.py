"""World info / lorebook scanner for keyword-activated context injection.

Scans recent chat messages for keywords defined in a character book's entries
and returns matching entries grouped by their insertion position
(``before_char`` or ``after_char``).
"""

from rpbot.prompt.models import CharacterBook, WorldInfoEntry


class WorldInfoScanner:
    """Scans messages against a character book to find activated entries.

    Parameters:
        book: The character book to scan against, or *None* for a no-op scanner.
    """

    def __init__(self, book: CharacterBook | None) -> None:
        self._book = book

    def scan(
        self,
        messages: list[str],
        scan_depth: int | None = None,
    ) -> tuple[list[WorldInfoEntry], list[WorldInfoEntry]]:
        """Find world info entries whose keywords match recent messages.

        Args:
            messages: List of message content strings (most recent last).
            scan_depth: Number of recent messages to scan. If *None*, uses
                the book's ``scan_depth`` setting. If no book, returns empty.

        Returns:
            A tuple of ``(before_char_entries, after_char_entries)``, each
            sorted by priority (descending) then insertion_order (ascending).
        """
        if not self._book or not self._book.entries:
            return [], []

        depth = scan_depth if scan_depth is not None else self._book.scan_depth
        recent = messages[-depth:] if depth > 0 else messages
        scan_text = "\n".join(recent)

        before: list[WorldInfoEntry] = []
        after: list[WorldInfoEntry] = []

        for entry in self._book.entries:
            if not entry.enabled:
                continue
            if not self._entry_matches(entry, scan_text):
                continue
            if entry.position == "before_char":
                before.append(entry)
            else:
                after.append(entry)

        key = _sort_key
        return sorted(before, key=key), sorted(after, key=key)

    @staticmethod
    def _entry_matches(entry: WorldInfoEntry, text: str) -> bool:
        """Check whether an entry's keywords match the given text."""
        if entry.constant:
            return True

        if not entry.keys:
            return False

        primary_hit = _any_keyword_in(entry.keys, text, entry.case_sensitive)
        if not primary_hit:
            return False

        if entry.selective and entry.secondary_keys:
            return _any_keyword_in(entry.secondary_keys, text, entry.case_sensitive)

        return True


def _any_keyword_in(keywords: list[str], text: str, case_sensitive: bool) -> bool:
    """Return True if any keyword is a substring of text."""
    if case_sensitive:
        return any(kw in text for kw in keywords if kw)
    text_lower = text.lower()
    return any(kw.lower() in text_lower for kw in keywords if kw)


def _sort_key(entry: WorldInfoEntry) -> tuple[int, int]:
    """Sort by priority descending, then insertion_order ascending."""
    return (-entry.priority, entry.insertion_order)
