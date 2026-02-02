"""Pydantic models for SillyTavern-compatible character cards.

Supports the V2 spec (default, widest ecosystem compatibility) with V1 as a
subset and V3 as a forward-looking placeholder. These models parse character
card JSON — they do NOT define the wire format sent to the LLM.

Reference: https://github.com/malfoyslastname/character-card-spec-v2
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class WorldInfoEntry(BaseModel):
    """A single lorebook/world info entry within a character book."""

    keys: list[str] = Field(default_factory=list)
    secondary_keys: list[str] = Field(default_factory=list)
    content: str = ""
    enabled: bool = True
    insertion_order: int = 0
    case_sensitive: bool = False
    selective: bool = False
    constant: bool = False
    position: Literal["before_char", "after_char"] = "before_char"
    priority: int = 10
    extensions: dict[str, Any] = Field(default_factory=dict)


class CharacterBook(BaseModel):
    """A collection of world info entries attached to a character card."""

    name: str = ""
    description: str = ""
    scan_depth: int = 2
    token_budget: int = 2048
    recursive_scanning: bool = False
    entries: list[WorldInfoEntry] = Field(default_factory=list)
    extensions: dict[str, Any] = Field(default_factory=dict)


class CharacterCardV1(BaseModel):
    """V1 character card — basic fields only."""

    name: str = ""
    description: str = ""
    personality: str = ""
    scenario: str = ""
    first_mes: str = ""
    mes_example: str = ""


class CharacterCardV2(BaseModel):
    """V2 character card — the most widely supported format.

    Extends V1 with system prompt, post-history instructions, character book,
    and metadata fields. This is the default format used by SillyTavern,
    Chub.ai, and RisuAI.
    """

    name: str = ""
    description: str = ""
    personality: str = ""
    scenario: str = ""
    first_mes: str = ""
    mes_example: str = ""
    creator_notes: str = ""
    system_prompt: str = ""
    post_history_instructions: str = ""
    alternate_greetings: list[str] = Field(default_factory=list)
    character_book: CharacterBook | None = None
    tags: list[str] = Field(default_factory=list)
    creator: str = ""
    character_version: str = ""
    extensions: dict[str, Any] = Field(default_factory=dict)


class CharacterCardV3(BaseModel):
    """V3 character card — extends V2 with additional metadata.

    Placeholder for the evolving V3 spec. Includes all V2 fields plus
    assets, nickname, and date tracking.
    """

    name: str = ""
    description: str = ""
    personality: str = ""
    scenario: str = ""
    first_mes: str = ""
    mes_example: str = ""
    creator_notes: str = ""
    system_prompt: str = ""
    post_history_instructions: str = ""
    alternate_greetings: list[str] = Field(default_factory=list)
    character_book: CharacterBook | None = None
    tags: list[str] = Field(default_factory=list)
    creator: str = ""
    character_version: str = ""
    extensions: dict[str, Any] = Field(default_factory=dict)
    # V3-specific fields
    nickname: str = ""
    group_only_greetings: list[str] = Field(default_factory=list)
    creation_date: str = ""
    modification_date: str = ""
    source: list[str] = Field(default_factory=list)
    assets: list[dict[str, Any]] = Field(default_factory=list)


class CharacterCard(BaseModel):
    """Unified character card wrapper with spec version discrimination.

    The ``data`` field holds the actual card payload. Use ``spec_version``
    to determine which model to expect.
    """

    spec: str = "chara_card_v2"
    spec_version: str = "2.0"
    data: CharacterCardV1 | CharacterCardV2 | CharacterCardV3

    def as_v2(self) -> CharacterCardV2:
        """Return the card data as a V2 instance.

        V1 cards are upcast by copying shared fields into a V2 model.
        V3 cards are downcast by copying shared V2 fields.
        """
        if isinstance(self.data, CharacterCardV2):
            return self.data
        if isinstance(self.data, CharacterCardV3):
            return CharacterCardV2(
                **{
                    k: v
                    for k, v in self.data.model_dump().items()
                    if k in CharacterCardV2.model_fields
                }
            )
        # V1 → V2: shared fields only, rest defaults
        return CharacterCardV2(**self.data.model_dump())
