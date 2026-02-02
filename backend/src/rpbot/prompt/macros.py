"""Macro resolution engine for SillyTavern-compatible template syntax.

Replaces ``{{char}}``, ``{{user}}``, and other macros in character card text
with their runtime values. Uses a single-pass replacement strategy — no
nested macro support, no STscript execution.
"""

from __future__ import annotations

import re
from datetime import datetime


class MacroEngine:
    """Resolves SillyTavern ``{{macro}}`` placeholders in text.

    Parameters:
        char_name: Character name (replaces ``{{char}}``)
        user_name: User name (replaces ``{{user}}``)
        description: Character description (replaces ``{{description}}``)
        personality: Character personality (replaces ``{{personality}}``)
        scenario: Scenario text (replaces ``{{scenario}}``)
        mes_example: Example messages (replaces ``{{mesExamples}}``)
    """

    _MACRO_PATTERN = re.compile(r"\{\{(\w+)\}\}")

    def __init__(
        self,
        *,
        char_name: str = "",
        user_name: str = "User",
        description: str = "",
        personality: str = "",
        scenario: str = "",
        mes_example: str = "",
    ) -> None:
        self._static_macros: dict[str, str] = {
            "char": char_name,
            "user": user_name,
            "description": description,
            "personality": personality,
            "scenario": scenario,
            "mesExamples": mes_example,
        }

    def resolve(self, text: str, *, original: str | None = None) -> str:
        """Replace all known macros in *text* with their values.

        Args:
            text: The template string containing ``{{macro}}`` placeholders.
            original: Value for ``{{original}}`` (typically the default system
                prompt). If *None*, ``{{original}}`` is left as-is.

        Returns:
            The resolved string. Unknown macros are left untouched.
        """
        if not text:
            return text

        def _replace(match: re.Match[str]) -> str:
            name = match.group(1)
            # Static macros (char, user, description, etc.)
            if name in self._static_macros:
                return self._static_macros[name]
            # {{original}} — default system prompt injection point
            if name == "original" and original is not None:
                return original
            # Dynamic macros
            if name == "time":
                return datetime.now().strftime("%H:%M")
            if name == "date":
                return datetime.now().strftime("%Y-%m-%d")
            # Unknown macro — leave as-is
            return match.group(0)

        return self._MACRO_PATTERN.sub(_replace, text)
