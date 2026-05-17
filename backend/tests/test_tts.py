"""Tests for TTS provider abstraction, qwen3-tts provider, and API endpoints.

Tests the QwenTTSProvider class, the create_tts_provider factory,
and the /v1/tts/* API endpoints.
Uses mocked httpx responses to avoid requiring a real TTS server.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from rpbot.app import create_app
from rpbot.tts import TTSResult, TTSVoice, create_tts_provider
from rpbot.tts_qwen import QwenTTSProvider


class TestQwenTTSProvider:
    """Tests for the QwenTTSProvider class."""

    @pytest.fixture
    def mock_settings(self):
        """Create mock settings for TTS client."""
        settings = MagicMock()
        settings.tts_base_url = "http://localhost:7860"
        settings.tts_model_size = "1.7B"
        return settings

    @pytest.fixture
    def tts_client(self, mock_settings):
        """Create a TTS client with mock settings."""
        return QwenTTSProvider(mock_settings)

    def test_init(self, tts_client, mock_settings):
        """Test QwenTTSProvider initialization."""
        assert tts_client._base_url == mock_settings.tts_base_url
        assert tts_client._default_model_size == mock_settings.tts_model_size
        assert not tts_client._available

    def test_provider_name(self, tts_client):
        """Test provider name."""
        assert tts_client.provider_name == "qwen3-tts"

    def test_list_voices(self, tts_client):
        """Test listing available voices."""
        voices = tts_client.list_voices()
        assert len(voices) > 0
        assert all(isinstance(v, TTSVoice) for v in voices)
        # Check that preset voices are included
        voice_names = [v.name for v in voices]
        assert "Ryan" in voice_names
        assert "Samantha" in voice_names

    @pytest.mark.asyncio
    async def test_check_health_success(self, tts_client):
        """Test health check when server is available."""
        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch.object(tts_client._client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await tts_client.check_health()

        assert result is True
        assert tts_client._available is True
        mock_get.assert_called_once_with("http://localhost:7860/info")

    @pytest.mark.asyncio
    async def test_check_health_failure(self, tts_client):
        """Test health check when server is unavailable."""
        with patch.object(tts_client._client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = httpx.HTTPError("Connection refused")
            result = await tts_client.check_health()

        assert result is False
        assert tts_client._available is False

    @pytest.mark.asyncio
    async def test_generate_server_unavailable(self, tts_client):
        """Test generate raises ConnectionError when server unavailable."""
        with patch.object(tts_client._client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = httpx.HTTPError("Connection refused")

            with pytest.raises(ConnectionError, match="TTS server is not available"):
                await tts_client.generate("Hello world")

    @pytest.mark.asyncio
    async def test_generate_success(self, tts_client):
        """Test successful TTS generation."""
        # Make health check pass
        tts_client._available = True

        # Mock the predict and file fetch responses
        predict_response = MagicMock()
        predict_response.status_code = 200
        predict_response.json.return_value = {"data": [{"path": "/tmp/output.wav"}, "success"]}

        audio_response = MagicMock()
        audio_response.status_code = 200
        audio_response.content = b"RIFF....WAVEfmt "  # Fake WAV header

        with (
            patch.object(tts_client._client, "post", new_callable=AsyncMock) as mock_post,
            patch.object(tts_client._client, "get", new_callable=AsyncMock) as mock_get,
        ):
            mock_post.return_value = predict_response
            mock_get.return_value = audio_response

            result = await tts_client.generate(
                text="Hello world",
                speaker="Ryan",
                language="English",
            )

        assert isinstance(result, TTSResult)
        assert result.audio_data == b"RIFF....WAVEfmt "
        assert result.format == "wav"

    @pytest.mark.asyncio
    async def test_close(self, tts_client):
        """Test client close."""
        with patch.object(tts_client._client, "aclose", new_callable=AsyncMock) as mock_close:
            await tts_client.close()
            mock_close.assert_called_once()


class TestTTSVoice:
    """Tests for the TTSVoice dataclass."""

    def test_voice_creation(self):
        """Test creating a TTSVoice."""
        voice = TTSVoice(
            id="test-voice",
            name="Test Voice",
            language="English",
            gender="female",
            is_custom=True,
        )
        assert voice.id == "test-voice"
        assert voice.name == "Test Voice"
        assert voice.language == "English"
        assert voice.gender == "female"
        assert voice.is_custom is True

    def test_voice_defaults(self):
        """Test TTSVoice default values."""
        voice = TTSVoice(id="v1", name="Voice", language="en")
        assert voice.gender is None
        assert voice.is_custom is False


class TestTTSResult:
    """Tests for the TTSResult dataclass."""

    def test_result_creation(self):
        """Test creating a TTSResult."""
        result = TTSResult(
            audio_data=b"audio bytes",
            format="wav",
            duration_ms=1500,
            status="success",
        )
        assert result.audio_data == b"audio bytes"
        assert result.format == "wav"
        assert result.duration_ms == 1500
        assert result.status == "success"

    def test_result_defaults(self):
        """Test TTSResult default values."""
        result = TTSResult(audio_data=b"data")
        assert result.format == "wav"
        assert result.duration_ms is None
        assert result.status == "success"


class TestCreateTTSProvider:
    """Tests for the create_tts_provider factory."""

    def test_create_qwen_provider(self):
        """Test creating qwen3-tts provider (default)."""
        settings = MagicMock()
        settings.tts_provider = "qwen3-tts"
        settings.tts_base_url = "http://localhost:7860"
        settings.tts_model_size = "1.7B"

        provider = create_tts_provider(settings)
        assert isinstance(provider, QwenTTSProvider)
        assert provider.provider_name == "qwen3-tts"

    def test_create_default_provider(self):
        """Test that unknown provider falls back to qwen3-tts."""
        settings = MagicMock()
        settings.tts_provider = "unknown"
        settings.tts_base_url = "http://localhost:7860"
        settings.tts_model_size = "1.7B"

        provider = create_tts_provider(settings)
        assert isinstance(provider, QwenTTSProvider)


class TestTTSAPIEndpoints:
    """Tests for the TTS API endpoints."""

    @pytest.fixture
    def mock_tts_client(self):
        """Create a mock TTS client."""
        mock = MagicMock()
        mock.provider_name = "qwen3-tts"
        mock.close = AsyncMock()
        mock.check_health = AsyncMock()
        mock.generate = AsyncMock()
        mock.list_voices.return_value = [
            TTSVoice(id="ryan", name="Ryan", language="English", gender="male"),
            TTSVoice(id="custom1", name="Custom", language="English", is_custom=True),
        ]
        return mock

    @pytest.fixture
    def client(self, mock_tts_client):
        """Create test client with mocked TTS."""
        app = create_app()
        with TestClient(app) as c:
            # Mock both LLM and TTS clients
            app.state.llm_client = AsyncMock()
            app.state.llm_client.close = AsyncMock()
            app.state.tts_client = mock_tts_client
            yield c

    def test_get_tts_status_available(self, client, mock_tts_client):
        """Test TTS status endpoint when available."""
        mock_tts_client.check_health = AsyncMock(return_value=True)

        response = client.get("/v1/tts/status")

        assert response.status_code == 200
        data = response.json()
        assert data["available"] is True
        assert data["provider"] == "qwen3-tts"

    def test_get_tts_status_unavailable(self, client, mock_tts_client):
        """Test TTS status endpoint when unavailable."""
        mock_tts_client.check_health = AsyncMock(return_value=False)

        response = client.get("/v1/tts/status")

        assert response.status_code == 200
        data = response.json()
        assert data["available"] is False

    def test_list_voices(self, client, mock_tts_client):
        """Test listing TTS voices."""
        response = client.get("/v1/tts/voices")

        assert response.status_code == 200
        data = response.json()
        assert "voices" in data
        assert "custom_voices" in data
        # Non-custom voice
        assert len(data["voices"]) == 1
        assert data["voices"][0]["name"] == "Ryan"
        # Custom voice
        assert len(data["custom_voices"]) == 1
        assert data["custom_voices"][0]["name"] == "Custom"

    def test_generate_tts_success(self, client, mock_tts_client):
        """Test successful TTS generation."""
        mock_tts_client.generate = AsyncMock(return_value=TTSResult(audio_data=b"RIFF....WAVEfmt "))

        response = client.post(
            "/v1/tts/generate",
            json={"text": "Hello world", "voice": "Ryan"},
        )

        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/wav"
        assert response.content == b"RIFF....WAVEfmt "

    def test_generate_tts_with_emotion(self, client, mock_tts_client):
        """Test TTS generation with emotion instruction."""
        mock_tts_client.generate = AsyncMock(return_value=TTSResult(audio_data=b"audio"))

        response = client.post(
            "/v1/tts/generate",
            json={
                "text": "I'm so excited!",
                "voice": "Samantha",
                "emotion": "Speak with enthusiasm",
            },
        )

        assert response.status_code == 200
        mock_tts_client.generate.assert_called_once()
        call_kwargs = mock_tts_client.generate.call_args.kwargs
        assert call_kwargs["instruct"] == "Speak with enthusiasm"

    def test_generate_tts_connection_error(self, client, mock_tts_client):
        """Test TTS generation when server unavailable."""
        mock_tts_client.generate = AsyncMock(side_effect=ConnectionError("TTS server unavailable"))

        response = client.post(
            "/v1/tts/generate",
            json={"text": "Hello"},
        )

        assert response.status_code == 503
        assert "TTS server unavailable" in response.json()["detail"]

    def test_generate_tts_generic_error(self, client, mock_tts_client):
        """Test TTS generation with unexpected error."""
        mock_tts_client.generate = AsyncMock(side_effect=RuntimeError("Unexpected error"))

        response = client.post(
            "/v1/tts/generate",
            json={"text": "Hello"},
        )

        assert response.status_code == 500
        assert "TTS generation failed" in response.json()["detail"]

    def test_generate_tts_missing_text(self, client):
        """Test TTS generation without required text field."""
        response = client.post("/v1/tts/generate", json={})

        assert response.status_code == 422  # Validation error

    def test_status_shows_dynamic_provider(self, client, mock_tts_client):
        """Test that status endpoint uses provider_name dynamically."""
        mock_tts_client.provider_name = "kokoro"
        mock_tts_client.check_health = AsyncMock(return_value=True)

        response = client.get("/v1/tts/status")

        data = response.json()
        assert data["provider"] == "kokoro"
        assert data["base_url"] is None  # kokoro has no base_url
