"""Tests for character card Pydantic models (V1/V2/V3 parsing)."""

from rpbot.prompt.models import (
    CharacterBook,
    CharacterCard,
    CharacterCardV1,
    CharacterCardV2,
    CharacterCardV3,
    WorldInfoEntry,
)


class TestWorldInfoEntry:
    def test_defaults(self):
        entry = WorldInfoEntry()
        assert entry.keys == []
        assert entry.content == ""
        assert entry.enabled is True
        assert entry.position == "before_char"
        assert entry.constant is False
        assert entry.selective is False

    def test_custom_values(self):
        entry = WorldInfoEntry(
            keys=["dragon", "wyrm"],
            content="Dragons are ancient creatures.",
            case_sensitive=True,
            selective=True,
            secondary_keys=["fire"],
            priority=20,
        )
        assert entry.keys == ["dragon", "wyrm"]
        assert entry.priority == 20


class TestCharacterBook:
    def test_defaults(self):
        book = CharacterBook()
        assert book.scan_depth == 2
        assert book.token_budget == 2048
        assert book.entries == []

    def test_with_entries(self):
        book = CharacterBook(
            name="Lore",
            entries=[WorldInfoEntry(keys=["test"], content="info")],
        )
        assert len(book.entries) == 1


class TestCharacterCardV1:
    def test_minimal(self):
        card = CharacterCardV1(name="Alice")
        assert card.name == "Alice"
        assert card.description == ""

    def test_all_fields(self):
        card = CharacterCardV1(
            name="Alice",
            description="A curious girl",
            personality="Curious, adventurous",
            scenario="In Wonderland",
            first_mes="Hello!",
            mes_example="<START>\n{{user}}: Hi\n{{char}}: Hello!",
        )
        assert card.scenario == "In Wonderland"


class TestCharacterCardV2:
    def test_v2_specific_fields(self):
        card = CharacterCardV2(
            name="Alice",
            system_prompt="You are {{char}}.",
            post_history_instructions="Stay in character.",
            character_book=CharacterBook(name="Wonderland Lore"),
        )
        assert card.system_prompt == "You are {{char}}."
        assert card.character_book is not None
        assert card.character_book.name == "Wonderland Lore"

    def test_extensions_preserved(self):
        card = CharacterCardV2(
            name="Alice",
            extensions={"custom_field": "value"},
        )
        assert card.extensions["custom_field"] == "value"


class TestCharacterCardV3:
    def test_v3_specific_fields(self):
        card = CharacterCardV3(
            name="Alice",
            nickname="Ali",
            creation_date="2026-01-01",
            assets=[{"type": "icon", "uri": "icon.png"}],
        )
        assert card.nickname == "Ali"
        assert len(card.assets) == 1


class TestCharacterCard:
    def test_v2_card_parsing(self):
        card = CharacterCard(
            spec="chara_card_v2",
            spec_version="2.0",
            data=CharacterCardV2(name="Alice", description="Curious girl"),
        )
        assert card.as_v2().name == "Alice"

    def test_v1_upcast_to_v2(self):
        card = CharacterCard(
            spec="chara_card_v1",
            spec_version="1.0",
            data=CharacterCardV1(
                name="Bob",
                description="A builder",
                personality="Handy",
            ),
        )
        v2 = card.as_v2()
        assert isinstance(v2, CharacterCardV2)
        assert v2.name == "Bob"
        assert v2.personality == "Handy"
        assert v2.system_prompt == ""  # V2 default

    def test_v3_downcast_to_v2(self):
        card = CharacterCard(
            spec="chara_card_v3",
            spec_version="3.0",
            data=CharacterCardV3(
                name="Charlie",
                nickname="Chuck",
                system_prompt="Be nice.",
            ),
        )
        v2 = card.as_v2()
        assert isinstance(v2, CharacterCardV2)
        assert v2.name == "Charlie"
        assert v2.system_prompt == "Be nice."
        assert not hasattr(v2, "nickname") or "nickname" not in v2.model_fields

    def test_from_dict(self):
        """CharacterCard can be constructed from a raw dict (API payload)."""
        raw = {
            "spec": "chara_card_v2",
            "spec_version": "2.0",
            "data": {
                "name": "Alice",
                "description": "A curious girl",
            },
        }
        card = CharacterCard.model_validate(raw)
        assert card.as_v2().name == "Alice"
