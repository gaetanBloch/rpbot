"""Tests for the Kokoro TTS provider.

All tests mock the ``kokoro`` and ``soundfile`` packages so the actual
packages are not required in the test environment.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from rpbot.tts import TTSResult, TTSVoice

# numpy may not be installed in the test environment
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


class TestKokoroTTSProvider:
    """Tests for the KokoroTTSProvider class."""

    @pytest.fixture
    def mock_settings(self):
        settings = MagicMock()
        settings.tts_kokoro_lang = "a"
        settings.tts_kokoro_voice = "af_heart"
        settings.tts_kokoro_speed = 1.0
        return settings

    @pytest.fixture
    def provider(self, mock_settings):
        """Create a KokoroTTSProvider with mocked kokoro package."""
        with patch.dict("sys.modules", {"kokoro": MagicMock(), "soundfile": MagicMock(), "numpy": MagicMock()}):
            import importlib

            import rpbot.tts_kokoro as mod

            importlib.reload(mod)
            mod.KOKORO_AVAILABLE = True
            provider = mod.KokoroTTSProvider(mock_settings)
            return provider

    def test_provider_name(self, provider):
        assert provider.provider_name == "kokoro"

    def test_list_voices(self, provider):
        voices = provider.list_voices()
        assert len(voices) > 0
        assert all(isinstance(v, TTSVoice) for v in voices)
        voice_ids = [v.id for v in voices]
        assert "af_heart" in voice_ids
        assert "am_adam" in voice_ids

    def test_is_available_default(self, provider):
        assert provider.is_available is False

    @pytest.mark.asyncio
    async def test_check_health_available(self, provider):
        """Test health check when kokoro is installed and pipeline initializes."""
        mock_pipeline = MagicMock()
        with patch("rpbot.tts_kokoro.KOKORO_AVAILABLE", True):
            with patch("asyncio.to_thread", new_callable=AsyncMock) as mock_thread:
                mock_thread.return_value = mock_pipeline
                result = await provider.check_health()

        assert result is True
        assert provider.is_available is True

    @pytest.mark.asyncio
    async def test_check_health_not_installed(self, provider):
        """Test health check when kokoro is not installed."""
        with patch("rpbot.tts_kokoro.KOKORO_AVAILABLE", False):
            result = await provider.check_health()

        assert result is False
        assert provider.is_available is False

    @pytest.mark.asyncio
    async def test_check_health_init_failure(self, provider):
        """Test health check when pipeline initialization fails."""
        with patch("rpbot.tts_kokoro.KOKORO_AVAILABLE", True):
            with patch("asyncio.to_thread", new_callable=AsyncMock) as mock_thread:
                mock_thread.side_effect = RuntimeError("espeak-ng not found")
                result = await provider.check_health()

        assert result is False
        assert provider.is_available is False

    @pytest.mark.asyncio
    async def test_generate_success(self, provider):
        """Test successful TTS generation."""
        provider._available = True
        provider._pipeline = MagicMock()

        fake_wav = b"RIFF....WAVEfmt "
        call_count = 0

        async def ordered_side_effect(func, *args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # _generate_sync call — return fake audio array
                return MagicMock()
            else:
                # sf.write call — write to buffer
                buf = args[0]
                buf.write(fake_wav)
                return None

        with patch("asyncio.to_thread", new_callable=AsyncMock) as mock_thread:
            mock_thread.side_effect = ordered_side_effect
            result = await provider.generate(text="Hello", speaker="af_heart")

        assert isinstance(result, TTSResult)
        assert result.format == "wav"
        assert result.audio_data == fake_wav

    @pytest.mark.asyncio
    async def test_generate_not_available(self, provider):
        """Test generate raises when not available."""
        provider._available = False
        with patch("rpbot.tts_kokoro.KOKORO_AVAILABLE", False):
            with pytest.raises(ConnectionError, match="Kokoro TTS is not available"):
                await provider.generate(text="Hello")

    @pytest.mark.asyncio
    async def test_close(self, provider):
        """Test close releases the pipeline."""
        provider._pipeline = MagicMock()
        provider._available = True

        await provider.close()

        assert provider._pipeline is None
        assert provider.is_available is False

    def test_voice_name_to_id_mapping(self, provider):
        """Test that display names map to voice IDs."""
        assert provider._VOICE_NAME_TO_ID["Heart"] == "af_heart"
        assert provider._VOICE_NAME_TO_ID["Adam"] == "am_adam"

    @pytest.mark.skipif(not HAS_NUMPY, reason="numpy not installed")
    def test_generate_sync_concatenates_chunks(self, provider):
        """Test that _generate_sync concatenates multiple chunks."""
        chunk1 = np.ones(100, dtype=np.float32)
        chunk2 = np.ones(200, dtype=np.float32) * 2

        mock_pipeline = MagicMock()
        mock_pipeline.return_value = iter([
            ("text1", "ph1", chunk1),
            ("text2", "ph2", chunk2),
        ])
        provider._pipeline = mock_pipeline

        # Need real numpy for concatenation — re-import with real numpy
        import rpbot.tts_kokoro as mod
        mod.np = np

        result = provider._generate_sync("Hello world", "af_heart", 1.0)

        assert len(result) == 300
        assert result[0] == 1.0
        assert result[100] == 2.0

    def test_generate_sync_no_output(self, provider):
        """Test _generate_sync raises on empty output."""
        mock_pipeline = MagicMock()
        mock_pipeline.return_value = iter([])
        provider._pipeline = mock_pipeline

        with pytest.raises(ValueError, match="no audio output"):
            provider._generate_sync("Hello", "af_heart", 1.0)


class TestLangMap:
    """Tests for language code mapping."""

    def test_known_languages(self):
        from rpbot.tts_kokoro import LANG_MAP

        assert LANG_MAP["english"] == "a"
        assert LANG_MAP["british english"] == "b"
        assert LANG_MAP["french"] == "f"
        assert LANG_MAP["japanese"] == "j"
