"""Image Generation API endpoints.

Provides image generation via ComfyUI with prompt enhancement.
Compatible with SillyTavern's image generation extension API.
"""

import base64
import logging
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from rpbot.imagen import GenerationMode, GenerationRequest

logger = logging.getLogger("rpbot.api.imagen")

router = APIRouter(tags=["imagen"])


class ImageGenRequest(BaseModel):
    """Request body for image generation."""

    prompt: str = Field(..., description="Generation prompt or context")
    mode: Literal["scene", "character", "user", "both", "full", "custom"] = Field(
        default="full", description="Generation mode"
    )
    character_name: str | None = Field(default=None, description="Character name")
    character_appearance: str | None = Field(default=None, description="Character appearance")
    user_name: str | None = Field(default=None, description="User name")
    user_appearance: str | None = Field(default=None, description="User appearance")
    scene_context: str | None = Field(default=None, description="Scene/setting description")
    enhance: bool = Field(default=True, description="Apply prompt enhancement")
    width: int = Field(default=1024, ge=256, le=2048, description="Image width")
    height: int = Field(default=1024, ge=256, le=2048, description="Image height")
    seed: int = Field(default=-1, description="Random seed (-1 for random)")
    workflow: str = Field(default="zimage-turbo", description="ComfyUI workflow name")
    negative_prompt: str = Field(
        default="blurry, low quality, text, watermark, signature",
        description="Negative prompt",
    )


class ImageGenResponse(BaseModel):
    """Response for image generation."""

    image_base64: str = Field(..., description="Base64-encoded image data")
    image_url: str | None = Field(default=None, description="URL to fetch image (if stored)")
    prompt_used: str = Field(..., description="Final prompt sent to ComfyUI")
    enhanced_prompt: str | None = Field(default=None, description="Enhanced prompt if applied")
    seed: int = Field(..., description="Seed used for generation")
    workflow: str = Field(..., description="Workflow used")
    generation_time_ms: int = Field(..., description="Generation time in milliseconds")
    width: int = Field(..., description="Image width")
    height: int = Field(..., description="Image height")


class ImageGenStatusResponse(BaseModel):
    """ImageGen service status."""

    available: bool
    provider: str = "comfyui"
    base_url: str
    workflows: list[str] = []


class WorkflowInfo(BaseModel):
    """Workflow template information."""

    name: str
    description: str


class WorkflowListResponse(BaseModel):
    """Response for workflow listing."""

    workflows: list[WorkflowInfo]


@router.get("/v1/images/status", response_model=ImageGenStatusResponse)
async def get_imagen_status(request: Request) -> ImageGenStatusResponse:
    """Get image generation service status."""
    imagen_client = request.app.state.imagen_client
    settings = request.app.state._settings

    available = await imagen_client.check_health()
    workflows = [w.name for w in imagen_client.list_workflows()]

    return ImageGenStatusResponse(
        available=available,
        provider="comfyui",
        base_url=settings.comfyui_base_url,
        workflows=workflows,
    )


@router.get("/v1/images/workflows", response_model=WorkflowListResponse)
async def list_workflows(request: Request) -> WorkflowListResponse:
    """List available ComfyUI workflows."""
    imagen_client = request.app.state.imagen_client
    workflows = imagen_client.list_workflows()

    return WorkflowListResponse(
        workflows=[WorkflowInfo(name=w.name, description=w.description) for w in workflows]
    )


@router.post("/v1/images/generate", response_model=ImageGenResponse)
async def generate_image(request: Request, body: ImageGenRequest) -> ImageGenResponse:
    """Generate an image using ComfyUI.

    Supports multiple generation modes:
    - scene: Environment/setting only
    - character: Character appearance only
    - user: User persona appearance only
    - both: Character + user together
    - full: Complete scene with all elements
    - custom: Use prompt as-is
    """
    imagen_client = request.app.state.imagen_client
    llm_client = request.app.state.llm_client
    settings = request.app.state._settings

    # Map mode string to enum
    mode_map = {
        "scene": GenerationMode.SCENE_ONLY,
        "character": GenerationMode.CHARACTER_ONLY,
        "user": GenerationMode.USER_ONLY,
        "both": GenerationMode.CHARACTER_AND_USER,
        "full": GenerationMode.FULL_SCENE,
        "custom": GenerationMode.CUSTOM,
    }

    gen_request = GenerationRequest(
        prompt=body.prompt,
        mode=mode_map.get(body.mode, GenerationMode.FULL_SCENE),
        character_name=body.character_name,
        character_appearance=body.character_appearance,
        user_name=body.user_name,
        user_appearance=body.user_appearance,
        scene_context=body.scene_context,
        enhance=body.enhance,
        width=body.width,
        height=body.height,
        seed=body.seed,
        workflow=body.workflow,
        negative_prompt=body.negative_prompt,
    )

    # Enhance prompt via LLM if requested and enabled
    enhanced_prompt = None
    if body.enhance and settings.imagen_auto_enhance:
        try:
            raw_prompt = imagen_client._build_prompt(gen_request)
            enhanced_prompt = await imagen_client.enhance_prompt(llm_client, raw_prompt)
            logger.info("Prompt enhanced for image generation")
        except Exception as e:
            logger.warning("Prompt enhancement failed, using raw prompt: %s", e)
            enhanced_prompt = None

    try:
        result = await imagen_client.generate(gen_request, enhanced_prompt)

        # Encode image as base64
        image_base64 = base64.b64encode(result.image_data).decode("utf-8")

        return ImageGenResponse(
            image_base64=image_base64,
            image_url=None,
            prompt_used=result.prompt_used,
            enhanced_prompt=result.enhanced_prompt,
            seed=result.seed,
            workflow=result.workflow,
            generation_time_ms=result.generation_time_ms,
            width=result.width,
            height=result.height,
        )

    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except TimeoutError as e:
        raise HTTPException(status_code=504, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image generation failed: {e}") from e
