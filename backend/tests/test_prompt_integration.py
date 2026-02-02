"""Integration tests for the full prompt pipeline (build_prompt)."""

from rpbot.models import ChatMessage, ChatRequest
from rpbot.prompt import build_prompt
from rpbot.prompt.models import (
    CharacterBook,
    CharacterCard,
    CharacterCardV2,
    WorldInfoEntry,
)


def _card_with_lorebook() -> CharacterCard:
    """Create a V2 card with a lorebook for integration testing."""
    return CharacterCard(
        spec="chara_card_v2",
        spec_version="2.0",
        data=CharacterCardV2(
            name="Elara",
            description="{{char}} is an elven mage from the Silver Tower.",
            personality="Wise, patient, and slightly mischievous.",
            scenario="{{user}} has entered the Silver Tower seeking knowledge.",
            system_prompt="{{original}}\nYou are roleplaying as {{char}}.",
            post_history_instructions="Stay in character as {{char}}. Be descriptive.",
            mes_example=(
                "<START>\n{{user}}: What is this place?\n"
                "{{char}}: *smiles* Welcome to the Silver Tower."
            ),
            character_book=CharacterBook(
                name="Silver Tower Lore",
                scan_depth=5,
                entries=[
                    WorldInfoEntry(
                        keys=["Silver Tower", "tower"],
                        content="The Silver Tower is an ancient magical academy.",
                        position="before_char",
                        priority=20,
                    ),
                    WorldInfoEntry(
                        keys=["magic", "spell"],
                        content="Magic in this world draws from moonlight.",
                        position="after_char",
                        priority=10,
                    ),
                    WorldInfoEntry(
                        content="The world is called Lunara.",
                        constant=True,
                        position="before_char",
                        priority=5,
                    ),
                    WorldInfoEntry(
                        keys=["secret"],
                        content="This should not appear.",
                        enabled=False,
                    ),
                ],
            ),
        ),
    )


class TestBuildPrompt:
    def test_full_pipeline(self):
        card = _card_with_lorebook()
        request = ChatRequest(
            messages=[
                ChatMessage(role="user", content="Tell me about the Silver Tower and magic"),
            ],
        )

        result = build_prompt(
            request,
            card,
            user_name="Traveler",
            default_system_prompt="You are a helpful roleplay assistant.",
        )

        # Result should be a new ChatRequest
        assert isinstance(result, ChatRequest)

        # Extract messages
        messages = result.messages
        roles = [m.role for m in messages]

        # Should have system messages, user message, and PHI
        assert roles[0] == "system"  # main system prompt
        assert roles[-1] == "system"  # post-history instructions
        assert "user" in roles

        # Check macro resolution in system prompt
        system_content = messages[0].content
        assert "Elara" in system_content  # {{char}} resolved
        assert "Traveler" in system_content  # {{user}} resolved
        assert "{{char}}" not in system_content
        assert "{{user}}" not in system_content

        # Check world info activation
        assert "Silver Tower is an ancient magical academy" in system_content
        assert "Magic in this world draws from moonlight" in system_content
        assert "The world is called Lunara" in system_content  # constant

        # Check disabled entry is excluded
        assert "should not appear" not in system_content

        # Check {{original}} expansion
        assert "You are a helpful roleplay assistant." in system_content
        assert "You are roleplaying as Elara" in system_content

        # Check PHI
        phi = messages[-1].content
        assert "Stay in character as Elara" in phi

    def test_preserves_request_fields(self):
        card = CharacterCard(
            data=CharacterCardV2(name="Test"),
        )
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hi")],
            model="test-model",
            temperature=0.5,
            max_tokens=100,
        )

        result = build_prompt(request, card)
        assert result.model == "test-model"
        assert result.temperature == 0.5
        assert result.max_tokens == 100

    def test_no_character_book(self):
        card = CharacterCard(
            data=CharacterCardV2(
                name="Simple",
                description="A simple character.",
            ),
        )
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hi")],
        )

        result = build_prompt(request, card)
        assert len(result.messages) >= 2  # system + user
        assert "A simple character." in result.messages[0].content

    def test_v1_card_works(self):
        from rpbot.prompt.models import CharacterCardV1

        card = CharacterCard(
            spec="chara_card_v1",
            spec_version="1.0",
            data=CharacterCardV1(
                name="OldChar",
                description="From the V1 era.",
            ),
        )
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hi")],
        )

        result = build_prompt(request, card)
        assert "From the V1 era." in result.messages[0].content

    def test_original_messages_preserved_in_output(self):
        card = CharacterCard(
            data=CharacterCardV2(name="Test", description="Desc"),
        )
        request = ChatRequest(
            messages=[
                ChatMessage(role="user", content="First message"),
                ChatMessage(role="assistant", content="Reply"),
                ChatMessage(role="user", content="Second message"),
            ],
        )

        result = build_prompt(request, card)
        contents = [m.content for m in result.messages]
        assert "First message" in contents
        assert "Reply" in contents
        assert "Second message" in contents
