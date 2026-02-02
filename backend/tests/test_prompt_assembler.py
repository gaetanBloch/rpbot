"""Tests for the PromptAssembler (layer ordering, macro resolution)."""

from rpbot.models import ChatMessage
from rpbot.prompt.assembler import PromptAssembler
from rpbot.prompt.models import CharacterCardV2, WorldInfoEntry


def _card(**kwargs) -> CharacterCardV2:
    defaults = {
        "name": "Alice",
        "description": "A curious girl in Wonderland.",
        "personality": "Adventurous and kind.",
        "scenario": "Alice is exploring a mysterious garden.",
    }
    defaults.update(kwargs)
    return CharacterCardV2(**defaults)


def _user_messages(*contents: str) -> list[ChatMessage]:
    return [ChatMessage(role="user", content=c) for c in contents]


class TestLayerOrdering:
    def test_basic_system_prompt_before_user_messages(self):
        assembler = PromptAssembler(_card())
        messages = assembler.build(
            user_messages=_user_messages("Hello"),
            world_info_before=[],
            world_info_after=[],
        )
        assert messages[0].role == "system"
        assert messages[-1].role == "user"
        assert messages[-1].content == "Hello"

    def test_description_personality_scenario_in_system(self):
        assembler = PromptAssembler(_card())
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        system_content = messages[0].content
        assert "A curious girl in Wonderland." in system_content
        assert "Adventurous and kind." in system_content
        assert "Alice is exploring a mysterious garden." in system_content

    def test_world_info_before_char_comes_first(self):
        assembler = PromptAssembler(_card())
        before = [WorldInfoEntry(content="Ancient lore about the garden.")]
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=before,
            world_info_after=[],
        )
        system_content = messages[0].content
        # Before-char world info should appear before description
        lore_pos = system_content.index("Ancient lore")
        desc_pos = system_content.index("A curious girl")
        assert lore_pos < desc_pos

    def test_world_info_after_char_comes_after_scenario(self):
        assembler = PromptAssembler(_card())
        after = [WorldInfoEntry(content="Magic rules of Wonderland.")]
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=after,
        )
        system_content = messages[0].content
        scenario_pos = system_content.index("mysterious garden")
        magic_pos = system_content.index("Magic rules")
        assert magic_pos > scenario_pos

    def test_post_history_instructions_appended_after_user_messages(self):
        card = _card(post_history_instructions="Always stay in character.")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        assert messages[-1].role == "system"
        assert messages[-1].content == "Always stay in character."
        # User message should be second-to-last
        assert messages[-2].role == "user"

    def test_example_messages_between_system_and_user(self):
        card = _card(mes_example="<START>\nUser: Hi\nAlice: Hello!")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Greetings"),
            world_info_before=[],
            world_info_after=[],
        )
        # System prompt, example messages (system), user message
        assert messages[0].role == "system"  # main system prompt
        assert messages[1].role == "system"  # mes_example
        assert "Alice: Hello!" in messages[1].content
        assert messages[2].role == "user"


class TestMacroResolution:
    def test_macros_resolved_in_description(self):
        card = _card(description="{{char}} is a curious girl.")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        assert "Alice is a curious girl." in messages[0].content

    def test_user_macro_resolved(self):
        card = _card(scenario="{{user}} meets {{char}}.")
        assembler = PromptAssembler(card, user_name="Bob")
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        assert "Bob meets Alice." in messages[0].content

    def test_original_macro_in_system_prompt(self):
        card = _card(system_prompt="{{original}}\nAlways be creative.")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
            default_system_prompt="You are a helpful assistant.",
        )
        system_content = messages[0].content
        assert "You are a helpful assistant." in system_content
        assert "Always be creative." in system_content


class TestCustomSystemPrompt:
    def test_character_system_prompt_included(self):
        card = _card(system_prompt="Be mysterious and poetic.")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        assert "Be mysterious and poetic." in messages[0].content

    def test_default_system_prompt_fallback(self):
        card = _card(system_prompt="")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
            default_system_prompt="Default prompt.",
        )
        assert "Default prompt." in messages[0].content


class TestEmptyFields:
    def test_empty_description_skipped(self):
        card = _card(description="", personality="Kind")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        # Should not have empty sections
        assert "\n\n\n" not in messages[0].content

    def test_no_system_message_when_all_empty(self):
        card = CharacterCardV2(name="Empty")
        assembler = PromptAssembler(card)
        messages = assembler.build(
            user_messages=_user_messages("Hi"),
            world_info_before=[],
            world_info_after=[],
        )
        # Only the user message
        assert len(messages) == 1
        assert messages[0].role == "user"
