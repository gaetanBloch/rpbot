"""qwen3-tts provider via Gradio API.

Wraps the qwen3-tts Gradio server for voice synthesis.
Supports preset speakers, voice cloning, and emotion/style control.
"""

import logging
from typing import ClassVar

import httpx

from rpbot.config import Settings
from rpbot.tts import TTSResult, TTSVoice

logger = logging.getLogger("rpbot.tts.qwen")


class QwenTTSProvider:
    """Async TTS provider for qwen3-tts Gradio server."""

    PRESET_VOICES: ClassVar[list[TTSVoice]] = [
        TTSVoice(id="ryan", name="Ryan", language="English", gender="male"),
        TTSVoice(id="samantha", name="Samantha", language="English", gender="female"),
        TTSVoice(id="alex", name="Alex", language="English", gender="male"),
        TTSVoice(id="emma", name="Emma", language="English", gender="female"),
    ]

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.tts_base_url
        self._default_model_size = settings.tts_model_size
        self._client = httpx.AsyncClient(timeout=60.0)
        self._available = False

    @property
    def provider_name(self) -> str:
        return "qwen3-tts"

    async def check_health(self) -> bool:
        """Check if the TTS server is available."""
        try:
            response = await self._client.get(f"{self._base_url}/info")
            self._available = response.status_code == 200
            return self._available
        except httpx.HTTPError:
            self._available = False
            return False

    @property
    def is_available(self) -> bool:
        return self._available

    def list_voices(self) -> list[TTSVoice]:
        return self.PRESET_VOICES.copy()

    async def generate(
        self,
        text: str,
        speaker: str = "Ryan",
        language: str = "English",
        instruct: str | None = None,
        **kwargs,
    ) -> TTSResult:
        """Generate speech from text using qwen3-tts."""
        if not self._available:
            await self.check_health()
            if not self._available:
                raise ConnectionError("TTS server is not available")

        model_size = kwargs.get("model_size") or self._default_model_size
        seed = kwargs.get("seed", -1)
        instruct = instruct or ""

        payload = {
            "data": [text, language, speaker, instruct, model_size, seed],
            "fn_index": 0,
        }

        logger.info("Generating TTS: speaker=%s, length=%d chars", speaker, len(text))

        try:
            response = await self._client.post(
                f"{self._base_url}/api/predict",
                json=payload,
            )
            response.raise_for_status()
            result = response.json()

            if "data" in result and len(result["data"]) >= 1:
                audio_info = result["data"][0]
                if isinstance(audio_info, dict) and "path" in audio_info:
                    audio_url = f"{self._base_url}/file={audio_info['path']}"
                    audio_response = await self._client.get(audio_url)
                    audio_response.raise_for_status()
                    return TTSResult(audio_data=audio_response.content)
                elif isinstance(audio_info, str):
                    audio_url = f"{self._base_url}/file={audio_info}"
                    audio_response = await self._client.get(audio_url)
                    audio_response.raise_for_status()
                    return TTSResult(audio_data=audio_response.content)

            raise ValueError("Unexpected TTS response format")

        except httpx.HTTPError as e:
            logger.error("TTS generation failed: %s", e)
            raise ConnectionError(f"TTS generation failed: {e}") from e

    async def clone_voice(
        self,
        ref_audio: bytes,
        ref_text: str,
        target_text: str,
        language: str = "English",
        model_size: str | None = None,
        seed: int = -1,
    ) -> TTSResult:
        """Not yet implemented."""
        raise NotImplementedError("Voice cloning is not yet implemented")

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
