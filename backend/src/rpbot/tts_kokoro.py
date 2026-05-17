"""Kokoro TTS provider — in-process neural TTS.

Uses the ``kokoro`` Python package for local text-to-speech synthesis.
No external server required. Requires ``espeak-ng`` system dependency.

Install: ``uv sync --extra kokoro`` (adds kokoro + soundfile).
"""

from __future__ import annotations

import asyncio
import io
import logging
from typing import TYPE_CHECKING, ClassVar

from rpbot.tts import TTSResult, TTSVoice

if TYPE_CHECKING:
    from rpbot.config import Settings

logger = logging.getLogger("rpbot.tts.kokoro")

try:
    import numpy as np
    import soundfile as sf
    from kokoro import KPipeline

    KOKORO_AVAILABLE = True
except ImportError:
    KOKORO_AVAILABLE = False

# Language string → Kokoro lang code
LANG_MAP: dict[str, str] = {
    "english": "a",
    "american english": "a",
    "british english": "b",
    "spanish": "e",
    "french": "f",
    "hindi": "h",
    "italian": "i",
    "japanese": "j",
    "portuguese": "p",
    "chinese": "z",
}

KOKORO_VOICES: list[TTSVoice] = [
    TTSVoice(id="af_heart", name="Heart", language="American English", gender="female"),
    TTSVoice(id="af_bella", name="Bella", language="American English", gender="female"),
    TTSVoice(id="af_nicole", name="Nicole", language="American English", gender="female"),
    TTSVoice(id="af_sarah", name="Sarah", language="American English", gender="female"),
    TTSVoice(id="af_sky", name="Sky", language="American English", gender="female"),
    TTSVoice(id="am_adam", name="Adam", language="American English", gender="male"),
    TTSVoice(id="am_michael", name="Michael", language="American English", gender="male"),
    TTSVoice(id="bf_emma", name="Emma (UK)", language="British English", gender="female"),
    TTSVoice(id="bf_isabella", name="Isabella (UK)", language="British English", gender="female"),
    TTSVoice(id="bm_george", name="George (UK)", language="British English", gender="male"),
    TTSVoice(id="bm_lewis", name="Lewis (UK)", language="British English", gender="male"),
]

SAMPLE_RATE = 24000


class KokoroTTSProvider:
    """TTS provider using the kokoro Python package (in-process)."""

    _VOICE_NAME_TO_ID: ClassVar[dict[str, str]] = {v.name: v.id for v in KOKORO_VOICES}

    def __init__(self, settings: Settings) -> None:
        self._lang_code = settings.tts_kokoro_lang
        self._default_voice = settings.tts_kokoro_voice
        self._speed = settings.tts_kokoro_speed
        self._pipeline = None
        self._available = False

    @property
    def provider_name(self) -> str:
        return "kokoro"

    async def check_health(self) -> bool:
        """Check if Kokoro is available and the pipeline can be initialized."""
        if not KOKORO_AVAILABLE:
            logger.warning("kokoro package not installed — run: uv sync --extra kokoro")
            self._available = False
            return False
        try:
            await self._ensure_pipeline()
            self._available = True
            return True
        except Exception as e:
            logger.error("Kokoro health check failed: %s", e)
            self._available = False
            return False

    @property
    def is_available(self) -> bool:
        return self._available

    def list_voices(self) -> list[TTSVoice]:
        return list(KOKORO_VOICES)

    async def generate(
        self,
        text: str,
        speaker: str = "af_heart",
        language: str = "English",
        instruct: str | None = None,
        **kwargs,
    ) -> TTSResult:
        """Generate speech from text using Kokoro.

        Args:
            text: Text to synthesize.
            speaker: Kokoro voice ID (e.g. ``af_heart``) or display name.
            language: Language name (used for lang code lookup).
            instruct: Ignored (Kokoro has no emotion control).
            **kwargs: Accepts ``speed`` (float).
        """
        if not self._available:
            await self.check_health()
            if not self._available:
                raise ConnectionError("Kokoro TTS is not available")

        if instruct:
            logger.debug("Kokoro ignores instruct parameter: %s", instruct)

        # Resolve display name → voice ID
        voice_id = self._VOICE_NAME_TO_ID.get(speaker, speaker)
        speed = kwargs.get("speed", self._speed)

        logger.info("Generating Kokoro TTS: voice=%s, length=%d chars", voice_id, len(text))

        audio = await asyncio.to_thread(self._generate_sync, text, voice_id, speed)

        # Encode to WAV bytes
        buf = io.BytesIO()
        await asyncio.to_thread(sf.write, buf, audio, SAMPLE_RATE, format="WAV")
        buf.seek(0)

        return TTSResult(audio_data=buf.read())

    def _generate_sync(self, text: str, voice_id: str, speed: float) -> np.ndarray:
        """Run Kokoro pipeline synchronously (called via to_thread)."""
        chunks = []
        generator = self._pipeline(text, voice=voice_id, speed=speed)
        for _graphemes, _phonemes, audio_chunk in generator:
            chunks.append(audio_chunk)
        if not chunks:
            raise ValueError("Kokoro produced no audio output")
        return np.concatenate(chunks)

    async def _ensure_pipeline(self) -> None:
        """Lazily initialize the Kokoro pipeline."""
        if self._pipeline is not None:
            return
        logger.info("Initializing Kokoro pipeline (lang_code=%s)...", self._lang_code)
        self._pipeline = await asyncio.to_thread(KPipeline, lang_code=self._lang_code)
        logger.info("Kokoro pipeline ready")

    async def close(self) -> None:
        """Release the pipeline to free memory."""
        if self._pipeline is not None:
            self._pipeline = None
            logger.info("Kokoro pipeline released")
        self._available = False
