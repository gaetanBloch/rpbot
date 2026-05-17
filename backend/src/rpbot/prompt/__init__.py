"""System prompt construction pipeline.

Assembles LLM system prompts from character card data, world info entries,
and user messages. Fully compatible with SillyTavern's character card spec
(V2 default, V1/V3 supported) and macro syntax.

Public API::

    from rpbot.prompt import build_prompt

    transformed = build_prompt(request, character_card, user_name="User")
"""

from rpbot.models import ChatRequest, content_as_text
from rpbot.prompt.assembler import PromptAssembler
from rpbot.prompt.models import CharacterBook, CharacterCard, WorldInfoEntry
from rpbot.prompt.worldinfo import WorldInfoScanner

__all__ = ["build_prompt"]


def build_prompt(
    request: ChatRequest,
    character_card: CharacterCard,
    user_name: str = "User",
    default_system_prompt: str = "",
    extra_entries: list[WorldInfoEntry] | None = None,
) -> ChatRequest:
    """Transform a chat request by injecting character card context.

    Pure function — takes inputs, returns a new :class:`ChatRequest` with
    transformed messages. No side effects, no state.

    Args:
        request: The original chat request with user messages.
        character_card: The character card to build the prompt from.
        user_name: Display name for the user (used in macro resolution).
        default_system_prompt: Fallback system prompt (``{{original}}``).
        extra_entries: Additional world info entries from standalone lorebooks.
            Merged with the character book entries before scanning.

    Returns:
        A new :class:`ChatRequest` with the messages list replaced by the
        assembled prompt (system messages + original history + PHI).
    """
    card_v2 = character_card.as_v2()

    # Merge extra entries with character book entries
    book = card_v2.character_book
    if extra_entries:
        existing = book.entries if book else []
        merged = list(existing) + list(extra_entries)
        book = CharacterBook(
            name=book.name if book else "",
            scan_depth=book.scan_depth if book else 2,
            token_budget=book.token_budget if book else 2048,
            recursive_scanning=book.recursive_scanning if book else False,
            entries=merged,
        )

    # Scan world info
    scanner = WorldInfoScanner(book)
    message_texts = [content_as_text(msg.content) for msg in request.messages]
    before, after = scanner.scan(message_texts)

    # Assemble prompt
    assembler = PromptAssembler(card_v2, user_name=user_name)
    new_messages = assembler.build(
        user_messages=request.messages,
        world_info_before=before,
        world_info_after=after,
        default_system_prompt=default_system_prompt,
    )

    return request.model_copy(update={"messages": new_messages})
