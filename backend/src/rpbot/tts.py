"""TTS provider abstraction, shared types, and factory.

Defines the TTSProvider protocol that all TTS backends implement,
shared dataclasses (TTSVoice, TTSResult), and a factory function
to instantiate the configured provider.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from rpbot.config import Settings

logger = logging.getLogger("rpbot.tts")


@dataclass
class TTSVoice:
    """A TTS voice preset or custom clone."""

    id: str
    name: str
    language: str
    gender: str | None = None
    is_custom: bool = False


@dataclass
class TTSResult:
    """Result of a TTS generation."""

    audio_data: bytes
    format: str = "wav"
    duration_ms: int | None = None
    status: str = "success"


@runtime_checkable
class TTSProvider(Protocol):
    """Protocol that all TTS backends must satisfy."""

    @property
    def provider_name(self) -> str: ...

    async def check_health(self) -> bool: ...

    @property
    def is_available(self) -> bool: ...

    def list_voices(self) -> list[TTSVoice]: ...

    async def generate(
        self,
        text: str,
        speaker: str = "Ryan",
        language: str = "English",
        instruct: str | None = None,
        **kwargs,
    ) -> TTSResult: ...

    async def close(self) -> None: ...


def create_tts_provider(settings: Settings) -> TTSProvider:
    """Create a TTS provider based on configuration.

    Uses ``settings.tts_provider`` to select the backend:
    - ``"qwen3-tts"`` (default) — qwen3-tts via Gradio API
    - ``"kokoro"`` — Kokoro TTS (in-process, requires ``kokoro`` package)
    """
    provider = settings.tts_provider
    if provider == "kokoro":
        from rpbot.tts_kokoro import KokoroTTSProvider

        return KokoroTTSProvider(settings)

    from rpbot.tts_qwen import QwenTTSProvider

    return QwenTTSProvider(settings)
