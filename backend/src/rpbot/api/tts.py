"""TTS API endpoints.

Provides text-to-speech generation via pluggable TTS providers.
Compatible with SillyTavern's TTS extension API.
"""

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(tags=["tts"])


class TTSGenerateRequest(BaseModel):
    """Request body for TTS generation."""

    text: str = Field(..., description="Text to synthesize")
    voice: str = Field(default="Ryan", description="Voice preset name")
    language: str = Field(default="English", description="Target language")
    emotion: str | None = Field(default=None, description="Emotion/style instruction")
    model_size: str | None = Field(default=None, description="Model size (0.6B, 1.5B, 1.7B)")
    seed: int = Field(default=-1, description="Random seed (-1 for random)")
    # SillyTavern compatibility fields
    character: str | None = Field(default=None, description="Character name (ST)")
    voice_settings: dict | None = Field(default=None, description="Voice settings override (ST)")


class TTSVoiceInfo(BaseModel):
    """Voice information."""

    id: str
    name: str
    language: str
    gender: str | None = None
    is_custom: bool = False


class TTSVoicesResponse(BaseModel):
    """Response for voice listing."""

    voices: list[TTSVoiceInfo]
    custom_voices: list[TTSVoiceInfo] = []


class TTSStatusResponse(BaseModel):
    """TTS service status."""

    available: bool
    provider: str = "qwen3-tts"
    base_url: str | None = None


@router.get("/v1/tts/status", response_model=TTSStatusResponse)
async def get_tts_status(request: Request) -> TTSStatusResponse:
    """Get TTS service status."""
    tts_client = request.app.state.tts_client
    settings = request.app.state._settings

    available = await tts_client.check_health()

    return TTSStatusResponse(
        available=available,
        provider=tts_client.provider_name,
        base_url=settings.tts_base_url if tts_client.provider_name == "qwen3-tts" else None,
    )


@router.get("/v1/tts/voices", response_model=TTSVoicesResponse)
async def list_voices(request: Request) -> TTSVoicesResponse:
    """List available TTS voices."""
    tts_client = request.app.state.tts_client
    voices = tts_client.list_voices()

    return TTSVoicesResponse(
        voices=[
            TTSVoiceInfo(
                id=v.id,
                name=v.name,
                language=v.language,
                gender=v.gender,
                is_custom=v.is_custom,
            )
            for v in voices
            if not v.is_custom
        ],
        custom_voices=[
            TTSVoiceInfo(
                id=v.id,
                name=v.name,
                language=v.language,
                gender=v.gender,
                is_custom=v.is_custom,
            )
            for v in voices
            if v.is_custom
        ],
    )


@router.post("/v1/tts/generate")
async def generate_tts(request: Request, body: TTSGenerateRequest) -> Response:
    """Generate speech from text.

    Returns audio data as WAV format.
    """
    tts_client = request.app.state.tts_client

    # Extract voice settings from ST format if present
    speaker = body.voice
    instruct = body.emotion
    model_size = body.model_size

    if body.voice_settings:
        speaker = body.voice_settings.get("speaker", speaker)
        instruct = body.voice_settings.get("instruct", instruct)
        model_size = body.voice_settings.get("model_size", model_size)

    try:
        result = await tts_client.generate(
            text=body.text,
            speaker=speaker,
            language=body.language,
            instruct=instruct,
            model_size=model_size or "",
            seed=body.seed,
        )

        return Response(
            content=result.audio_data,
            media_type="audio/wav",
            headers={
                "Content-Disposition": 'attachment; filename="tts_output.wav"',
            },
        )

    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {e}") from e
