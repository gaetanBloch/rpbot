"""Shared test fixtures for the RPBot test suite.

Fixtures defined here are automatically available to all test files in this
directory (and subdirectories). pytest discovers ``conftest.py`` files by
convention — no imports needed in test files.
"""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from rpbot.app import create_app
from rpbot.llm import LLMClient
from rpbot.models import ChatMessage
from rpbot.prompt.models import (
    CharacterBook,
    CharacterCard,
    CharacterCardV2,
    WorldInfoEntry,
)


@pytest.fixture
def mock_llm_client():
    """Create a mock LLM client that doesn't need a real server."""
    mock = AsyncMock(spec=LLMClient)
    mock.close = AsyncMock()
    return mock


@pytest.fixture
def app():
    """Create a fresh FastAPI application instance for each test."""
    return create_app()


@pytest.fixture
def client(app, mock_llm_client):
    """Provide a synchronous HTTP test client with a mocked LLM client.

    The TestClient context manager triggers the lifespan, which creates
    a real LLMClient. We replace it with the mock immediately after so
    tests don't need a running LLM server.
    """
    with TestClient(app) as c:
        app.state.llm_client = mock_llm_client
        yield c


@pytest.fixture
def sample_character_v2() -> CharacterCardV2:
    """A typical V2 character card for testing."""
    return CharacterCardV2(
        name="Elara",
        description="{{char}} is an elven mage from the Silver Tower.",
        personality="Wise, patient, and slightly mischievous.",
        scenario="{{user}} has entered the Silver Tower seeking knowledge.",
        system_prompt="{{original}}\nYou are roleplaying as {{char}}.",
        post_history_instructions="Stay in character as {{char}}.",
        mes_example="<START>\n{{user}}: Hello\n{{char}}: Welcome, traveler.",
    )


@pytest.fixture
def character_with_lorebook(sample_character_v2) -> CharacterCard:
    """A V2 card wrapped in CharacterCard with a lorebook attached."""
    sample_character_v2.character_book = CharacterBook(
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
        ],
    )
    return CharacterCard(
        spec="chara_card_v2",
        spec_version="2.0",
        data=sample_character_v2,
    )


@pytest.fixture
def vision_message():
    """A user message with both text and image content parts."""
    return ChatMessage(
        role="user",
        content=[
            {"type": "text", "text": "What do you see?"},
            {
                "type": "image_url",
                "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="},
            },
        ],
    )
