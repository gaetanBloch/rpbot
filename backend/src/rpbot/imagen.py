"""Image generation client for ComfyUI.

Provides async wrapper around the ComfyUI API for workflow-based image generation.
Supports prompt enhancement, multiple generation modes, and workflow management.
"""

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from uuid import uuid4

import httpx

from rpbot.config import Settings

logger = logging.getLogger("rpbot.imagen")


class GenerationMode(str, Enum):
    """Image generation modes determining what context to include."""

    SCENE_ONLY = "scene"
    CHARACTER_ONLY = "character"
    USER_ONLY = "user"
    CHARACTER_AND_USER = "both"
    FULL_SCENE = "full"
    CUSTOM = "custom"


@dataclass
class GenerationRequest:
    """Request for image generation."""

    prompt: str
    mode: GenerationMode = GenerationMode.FULL_SCENE
    character_name: str | None = None
    character_appearance: str | None = None
    user_name: str | None = None
    user_appearance: str | None = None
    scene_context: str | None = None
    enhance: bool = True
    width: int = 1024
    height: int = 1024
    seed: int = -1
    workflow: str = "zimage-turbo"
    negative_prompt: str = "blurry, low quality, text, watermark, signature"


@dataclass
class GenerationResult:
    """Result of image generation."""

    image_data: bytes
    prompt_used: str
    enhanced_prompt: str | None = None
    seed: int = 0
    workflow: str = "zimage-turbo"
    generation_time_ms: int = 0
    width: int = 1024
    height: int = 1024


@dataclass
class WorkflowTemplate:
    """A ComfyUI workflow template."""

    name: str
    description: str
    workflow_json: dict = field(default_factory=dict)


class ImageGenClient:
    """Async client for ComfyUI image generation."""

    _enhancer_template: str | None = None

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.comfyui_base_url
        self._workflow_dir = Path(settings.comfyui_workflow_dir).expanduser()
        self._default_workflow = settings.comfyui_workflow
        self._auto_enhance = settings.imagen_auto_enhance
        self._client = httpx.AsyncClient(timeout=120.0)
        self._available = False
        self._workflows: dict[str, WorkflowTemplate] = {}

    async def check_health(self) -> bool:
        """Check if ComfyUI server is available."""
        try:
            response = await self._client.get(f"{self._base_url}/system_stats")
            self._available = response.status_code == 200
            return self._available
        except httpx.HTTPError:
            self._available = False
            return False

    @property
    def is_available(self) -> bool:
        """Return cached availability status."""
        return self._available

    def load_workflows(self) -> None:
        """Load workflow templates from the workflow directory."""
        self._workflows.clear()
        if not self._workflow_dir.exists():
            logger.warning("Workflow directory does not exist: %s", self._workflow_dir)
            return

        for workflow_path in self._workflow_dir.glob("*.json"):
            try:
                with open(workflow_path) as f:
                    workflow_data = json.load(f)

                meta = workflow_data.get("_meta", {})
                name = workflow_path.stem
                self._workflows[name] = WorkflowTemplate(
                    name=name,
                    description=meta.get("description", ""),
                    workflow_json=workflow_data,
                )
                logger.info("Loaded workflow: %s", name)
            except (json.JSONDecodeError, OSError) as e:
                logger.error("Failed to load workflow %s: %s", workflow_path, e)

    def list_workflows(self) -> list[WorkflowTemplate]:
        """List available workflow templates."""
        if not self._workflows:
            self.load_workflows()
        return list(self._workflows.values())

    def _build_prompt(self, request: GenerationRequest) -> str:
        """Build the generation prompt based on mode and context."""
        parts = []

        if request.mode == GenerationMode.CUSTOM:
            return request.prompt

        is_scene_mode = request.mode in (GenerationMode.SCENE_ONLY, GenerationMode.FULL_SCENE)
        if is_scene_mode and request.scene_context:
            parts.append(f"Scene: {request.scene_context}")

        if (
            request.mode
            in (
                GenerationMode.CHARACTER_ONLY,
                GenerationMode.CHARACTER_AND_USER,
                GenerationMode.FULL_SCENE,
            )
            and request.character_appearance
        ):
            char_name = request.character_name or "Character"
            parts.append(f"{char_name}: {request.character_appearance}")

        if (
            request.mode
            in (
                GenerationMode.USER_ONLY,
                GenerationMode.CHARACTER_AND_USER,
                GenerationMode.FULL_SCENE,
            )
            and request.user_appearance
        ):
            user_name = request.user_name or "User"
            parts.append(f"{user_name}: {request.user_appearance}")

        # Add the explicit prompt if provided
        if request.prompt:
            parts.append(request.prompt)

        return ". ".join(parts) if parts else request.prompt

    def _prepare_workflow(self, request: GenerationRequest, prompt: str) -> dict:
        """Prepare a workflow by injecting variables."""
        workflow_name = request.workflow or self._default_workflow
        template = self._workflows.get(workflow_name)

        if not template:
            self.load_workflows()
            template = self._workflows.get(workflow_name)
            if not template:
                raise ValueError(f"Workflow not found: {workflow_name}")

        # Deep copy the workflow
        workflow = json.loads(json.dumps(template.workflow_json))

        # Remove metadata before sending to ComfyUI
        workflow.pop("_meta", None)

        # Replace placeholders
        seed = request.seed if request.seed >= 0 else int(time.time() * 1000) % 2147483647

        def replace_placeholders(obj: dict | list | str) -> dict | list | str:
            if isinstance(obj, dict):
                return {k: replace_placeholders(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_placeholders(v) for v in obj]
            elif isinstance(obj, str):
                return (
                    obj.replace("{{enhanced_prompt}}", prompt)
                    .replace("{{negative_prompt}}", request.negative_prompt)
                    .replace("{{seed}}", str(seed))
                    .replace("{{width}}", str(request.width))
                    .replace("{{height}}", str(request.height))
                )
            return obj

        return replace_placeholders(workflow)

    def _load_enhancer_template(self) -> str:
        """Load the prompt enhancer template from disk (cached after first load)."""
        if ImageGenClient._enhancer_template is None:
            base = Path(__file__).parent.parent.parent.parent
            template_path = base / "assets" / "prompts" / "image-enhancer.txt"
            ImageGenClient._enhancer_template = template_path.read_text(encoding="utf-8")
        return ImageGenClient._enhancer_template

    async def enhance_prompt(self, llm_client, raw_prompt: str) -> str:
        """Enhance a generation prompt via the LLM using the enhancer template.

        Args:
            llm_client: The LLMClient to use for enhancement.
            raw_prompt: The raw user prompt to enhance.

        Returns:
            The enhanced prompt text from the LLM response.
        """
        from rpbot.models import ChatMessage, ChatRequest

        template = self._load_enhancer_template()
        formatted = template.replace("{prompt}", raw_prompt)

        request = ChatRequest(
            messages=[ChatMessage(role="user", content=formatted)],
            temperature=0.7,
            max_tokens=1024,
        )

        response = await llm_client.complete(request)
        if response.choices:
            enhanced = response.choices[0].message.content.strip()
            logger.info("Prompt enhanced: %d → %d chars", len(raw_prompt), len(enhanced))
            return enhanced

        logger.warning("Prompt enhancement returned no choices, using raw prompt")
        return raw_prompt

    async def generate(
        self,
        request: GenerationRequest,
        enhanced_prompt: str | None = None,
    ) -> GenerationResult:
        """Generate an image using ComfyUI.

        Args:
            request: Generation request with prompt and settings
            enhanced_prompt: Pre-enhanced prompt (skips enhancement)

        Returns:
            GenerationResult with image data
        """
        if not self._available:
            await self.check_health()
            if not self._available:
                raise ConnectionError("ComfyUI server is not available")

        # Build prompt from mode and context
        raw_prompt = self._build_prompt(request)
        prompt_to_use = enhanced_prompt or raw_prompt

        logger.info(
            "Generating image: mode=%s, workflow=%s, size=%dx%d",
            request.mode.value,
            request.workflow,
            request.width,
            request.height,
        )

        # Prepare workflow with prompt injected
        workflow = self._prepare_workflow(request, prompt_to_use)

        start_time = time.monotonic()

        # Submit to ComfyUI
        client_id = str(uuid4())
        try:
            response = await self._client.post(
                f"{self._base_url}/prompt",
                json={"prompt": workflow, "client_id": client_id},
            )
            response.raise_for_status()
            result = response.json()
            prompt_id = result.get("prompt_id")

            if not prompt_id:
                raise ValueError("No prompt_id returned from ComfyUI")

            # Poll for completion
            image_data = await self._wait_for_completion(prompt_id)

            generation_time = int((time.monotonic() - start_time) * 1000)

            return GenerationResult(
                image_data=image_data,
                prompt_used=prompt_to_use,
                enhanced_prompt=enhanced_prompt,
                seed=request.seed,
                workflow=request.workflow,
                generation_time_ms=generation_time,
                width=request.width,
                height=request.height,
            )

        except httpx.HTTPError as e:
            logger.error("Image generation failed: %s", e)
            raise ConnectionError(f"Image generation failed: {e}") from e

    async def _wait_for_completion(
        self, prompt_id: str, timeout: float = 120.0, poll_interval: float = 0.5
    ) -> bytes:
        """Wait for generation to complete and return image data."""
        start = time.monotonic()

        while time.monotonic() - start < timeout:
            response = await self._client.get(f"{self._base_url}/history/{prompt_id}")
            if response.status_code == 200:
                history = response.json()
                if prompt_id in history:
                    outputs = history[prompt_id].get("outputs", {})
                    # Find the SaveImage node output
                    for _node_id, node_output in outputs.items():
                        if "images" in node_output:
                            image_info = node_output["images"][0]
                            filename = image_info["filename"]
                            subfolder = image_info.get("subfolder", "")
                            img_type = image_info.get("type", "output")

                            # Fetch the image
                            img_url = f"{self._base_url}/view"
                            params = {
                                "filename": filename,
                                "subfolder": subfolder,
                                "type": img_type,
                            }
                            img_response = await self._client.get(img_url, params=params)
                            img_response.raise_for_status()
                            return img_response.content

            await asyncio.sleep(poll_interval)

        raise TimeoutError(f"Image generation timed out after {timeout}s")

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
