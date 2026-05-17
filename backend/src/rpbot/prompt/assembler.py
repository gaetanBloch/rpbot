"""Prompt assembler that composes the final message list for the LLM.

Layers character card fields, world info entries, and user messages into the
SillyTavern-compatible prompt ordering:

1. World info (before_char)
2. Character description
3. Character personality
4. Scenario
5. World info (after_char)
6. System prompt (with {{original}} expansion)
7. Example messages (mes_example)
8. Chat history (user messages)
9. Post-history instructions
"""

from rpbot.models import ChatMessage, ContentPartText
from rpbot.prompt.macros import MacroEngine
from rpbot.prompt.models import CharacterCardV2, WorldInfoEntry


class PromptAssembler:
    """Assembles a complete prompt from character card data and user messages.

    Parameters:
        card: The V2 character card to build the prompt from.
        user_name: The user's display name for macro resolution.
    """

    def __init__(self, card: CharacterCardV2, user_name: str = "User") -> None:
        self._card = card
        self._engine = MacroEngine(
            char_name=card.name,
            user_name=user_name,
            description=card.description,
            personality=card.personality,
            scenario=card.scenario,
            mes_example=card.mes_example,
        )

    def build(
        self,
        user_messages: list[ChatMessage],
        world_info_before: list[WorldInfoEntry],
        world_info_after: list[WorldInfoEntry],
        default_system_prompt: str = "",
    ) -> list[ChatMessage]:
        """Build the final message list for the LLM.

        Args:
            user_messages: The original chat history from the request.
            world_info_before: Entries with position ``before_char``.
            world_info_after: Entries with position ``after_char``.
            default_system_prompt: Fallback system prompt (used as
                ``{{original}}`` in the character's system_prompt field).

        Returns:
            A new list of :class:`ChatMessage` with the system prompt
            prepended and post-history instructions appended.
        """
        resolve = self._engine.resolve
        sections: list[str] = []

        # 1. World info (before_char)
        for entry in world_info_before:
            content = resolve(entry.content)
            if content.strip():
                sections.append(content)

        # 2. Character description
        desc = resolve(self._card.description)
        if desc.strip():
            sections.append(desc)

        # 3. Character personality
        personality = resolve(self._card.personality)
        if personality.strip():
            sections.append(personality)

        # 4. Scenario
        scenario = resolve(self._card.scenario)
        if scenario.strip():
            sections.append(scenario)

        # 5. World info (after_char)
        for entry in world_info_after:
            content = resolve(entry.content)
            if content.strip():
                sections.append(content)

        # 6. System prompt (character's custom, {{original}} = default)
        sys_prompt = self._card.system_prompt
        if sys_prompt.strip():
            sections.append(resolve(sys_prompt, original=default_system_prompt))
        elif default_system_prompt.strip():
            sections.append(default_system_prompt)

        # Build the system message from combined sections
        messages: list[ChatMessage] = []
        if sections:
            messages.append(
                ChatMessage(
                    role="system",
                    content="\n\n".join(sections),
                )
            )

        # 7. Example messages (mes_example) — injected as a system message
        mes_example = resolve(self._card.mes_example)
        if mes_example.strip():
            messages.append(
                ChatMessage(
                    role="system",
                    content=mes_example,
                )
            )

        # 8. Chat history (user's original messages, with macro resolution)
        for msg in user_messages:
            if isinstance(msg.content, str):
                resolved_content = resolve(msg.content)
                if resolved_content != msg.content:
                    messages.append(ChatMessage(role=msg.role, content=resolved_content))
                else:
                    messages.append(msg)
            else:
                # Content array — resolve macros in text parts, preserve image parts
                resolved_parts = []
                for part in msg.content:
                    if isinstance(part, ContentPartText):
                        resolved_parts.append(ContentPartText(text=resolve(part.text)))
                    else:
                        resolved_parts.append(part)
                messages.append(ChatMessage(role=msg.role, content=resolved_parts))

        # 9. Post-history instructions
        phi = resolve(self._card.post_history_instructions)
        if phi.strip():
            messages.append(ChatMessage(role="system", content=phi))

        return messages
