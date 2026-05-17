"""Tests for ImageGen (Image Generation) client and API endpoints.

Tests the ImageGenClient class and the /v1/images/* API endpoints.
Uses mocked httpx responses to avoid requiring a real ComfyUI server.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient
from rpbot.app import create_app
from rpbot.imagen import (
    GenerationMode,
    GenerationRequest,
    GenerationResult,
    ImageGenClient,
    WorkflowTemplate,
)


class TestGenerationMode:
    """Tests for the GenerationMode enum."""

    def test_enum_values(self):
        """Test GenerationMode enum values."""
        assert GenerationMode.SCENE_ONLY.value == "scene"
        assert GenerationMode.CHARACTER_ONLY.value == "character"
        assert GenerationMode.USER_ONLY.value == "user"
        assert GenerationMode.CHARACTER_AND_USER.value == "both"
        assert GenerationMode.FULL_SCENE.value == "full"
        assert GenerationMode.CUSTOM.value == "custom"


class TestGenerationRequest:
    """Tests for the GenerationRequest dataclass."""

    def test_default_values(self):
        """Test GenerationRequest default values."""
        request = GenerationRequest(prompt="A sunset over mountains")
        assert request.prompt == "A sunset over mountains"
        assert request.mode == GenerationMode.FULL_SCENE
        assert request.width == 1024
        assert request.height == 1024
        assert request.seed == -1
        assert request.workflow == "zimage-turbo"
        assert request.enhance is True

    def test_custom_values(self):
        """Test GenerationRequest with custom values."""
        request = GenerationRequest(
            prompt="Test prompt",
            mode=GenerationMode.CHARACTER_ONLY,
            character_name="Luna",
            character_appearance="Silver hair, blue eyes",
            width=512,
            height=768,
            seed=42,
        )
        assert request.mode == GenerationMode.CHARACTER_ONLY
        assert request.character_name == "Luna"
        assert request.width == 512
        assert request.height == 768
        assert request.seed == 42


class TestGenerationResult:
    """Tests for the GenerationResult dataclass."""

    def test_result_creation(self):
        """Test creating a GenerationResult."""
        result = GenerationResult(
            image_data=b"\x89PNG\r\n\x1a\n",
            prompt_used="A beautiful sunset",
            enhanced_prompt="A beautiful sunset, golden hour lighting",
            seed=42,
            generation_time_ms=1500,
        )
        assert result.image_data == b"\x89PNG\r\n\x1a\n"
        assert result.prompt_used == "A beautiful sunset"
        assert result.enhanced_prompt == "A beautiful sunset, golden hour lighting"
        assert result.seed == 42
        assert result.generation_time_ms == 1500


class TestWorkflowTemplate:
    """Tests for the WorkflowTemplate dataclass."""

    def test_template_creation(self):
        """Test creating a WorkflowTemplate."""
        template = WorkflowTemplate(
            name="test-workflow",
            description="Test workflow for unit tests",
            workflow_json={"3": {"inputs": {"text": "{{enhanced_prompt}}"}}},
        )
        assert template.name == "test-workflow"
        assert template.description == "Test workflow for unit tests"
        assert "3" in template.workflow_json


class TestImageGenClient:
    """Tests for the ImageGenClient class."""

    @pytest.fixture
    def mock_settings(self, tmp_path):
        """Create mock settings for ImageGen client."""
        workflow_dir = tmp_path / "workflows"
        workflow_dir.mkdir()

        # Create a test workflow
        workflow_file = workflow_dir / "test-workflow.json"
        workflow_file.write_text(
            json.dumps(
                {
                    "_meta": {"description": "Test workflow"},
                    "3": {"inputs": {"text": "{{enhanced_prompt}}"}},
                }
            )
        )

        settings = MagicMock()
        settings.comfyui_base_url = "http://localhost:8188"
        settings.comfyui_workflow_dir = str(workflow_dir)
        settings.comfyui_workflow = "test-workflow"
        settings.imagen_auto_enhance = True
        return settings

    @pytest.fixture
    def imagen_client(self, mock_settings):
        """Create an ImageGen client with mock settings."""
        return ImageGenClient(mock_settings)

    def test_init(self, imagen_client, mock_settings):
        """Test ImageGenClient initialization."""
        assert imagen_client._base_url == mock_settings.comfyui_base_url
        assert not imagen_client._available

    @pytest.mark.asyncio
    async def test_check_health_success(self, imagen_client):
        """Test health check when server is available."""
        mock_response = MagicMock()
        mock_response.status_code = 200

        with patch.object(imagen_client._client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await imagen_client.check_health()

        assert result is True
        assert imagen_client._available is True
        mock_get.assert_called_once_with("http://localhost:8188/system_stats")

    @pytest.mark.asyncio
    async def test_check_health_failure(self, imagen_client):
        """Test health check when server is unavailable."""
        with patch.object(imagen_client._client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = httpx.HTTPError("Connection refused")
            result = await imagen_client.check_health()

        assert result is False
        assert imagen_client._available is False

    def test_load_workflows(self, imagen_client):
        """Test loading workflow templates from disk."""
        imagen_client.load_workflows()
        assert "test-workflow" in imagen_client._workflows
        template = imagen_client._workflows["test-workflow"]
        assert template.description == "Test workflow"

    def test_list_workflows(self, imagen_client):
        """Test listing available workflows."""
        workflows = imagen_client.list_workflows()
        assert len(workflows) == 1
        assert workflows[0].name == "test-workflow"

    def test_build_prompt_custom_mode(self, imagen_client):
        """Test prompt building with CUSTOM mode."""
        request = GenerationRequest(prompt="Exact prompt as-is", mode=GenerationMode.CUSTOM)
        result = imagen_client._build_prompt(request)
        assert result == "Exact prompt as-is"

    def test_build_prompt_scene_only(self, imagen_client):
        """Test prompt building with SCENE_ONLY mode."""
        request = GenerationRequest(
            prompt="Extra details",
            mode=GenerationMode.SCENE_ONLY,
            scene_context="A medieval castle at sunset",
        )
        result = imagen_client._build_prompt(request)
        assert "Scene: A medieval castle at sunset" in result
        assert "Extra details" in result

    def test_build_prompt_character_only(self, imagen_client):
        """Test prompt building with CHARACTER_ONLY mode."""
        request = GenerationRequest(
            prompt="Standing pose",
            mode=GenerationMode.CHARACTER_ONLY,
            character_name="Luna",
            character_appearance="Silver hair, blue eyes, elven features",
        )
        result = imagen_client._build_prompt(request)
        assert "Luna: Silver hair, blue eyes, elven features" in result

    def test_build_prompt_full_scene(self, imagen_client):
        """Test prompt building with FULL_SCENE mode."""
        request = GenerationRequest(
            prompt="Dramatic moment",
            mode=GenerationMode.FULL_SCENE,
            scene_context="Ancient library",
            character_name="Luna",
            character_appearance="Silver hair",
            user_name="Alex",
            user_appearance="Brown hair, casual clothes",
        )
        result = imagen_client._build_prompt(request)
        assert "Scene: Ancient library" in result
        assert "Luna: Silver hair" in result
        assert "Alex: Brown hair" in result

    def test_prepare_workflow_placeholder_replacement(self, imagen_client):
        """Test workflow preparation with placeholder replacement."""
        imagen_client.load_workflows()
        request = GenerationRequest(
            prompt="Test",
            workflow="test-workflow",
            seed=42,
            width=768,
            height=512,
            negative_prompt="ugly, bad",
        )
        workflow = imagen_client._prepare_workflow(request, "Enhanced prompt text")
        # Check that placeholder was replaced
        assert workflow["3"]["inputs"]["text"] == "Enhanced prompt text"
        # Check that _meta was removed
        assert "_meta" not in workflow

    def test_prepare_workflow_not_found(self, imagen_client):
        """Test workflow preparation with non-existent workflow."""
        request = GenerationRequest(prompt="Test", workflow="nonexistent")
        with pytest.raises(ValueError, match="Workflow not found"):
            imagen_client._prepare_workflow(request, "prompt")

    @pytest.mark.asyncio
    async def test_generate_server_unavailable(self, imagen_client):
        """Test generate raises ConnectionError when server unavailable."""
        with patch.object(imagen_client._client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = httpx.HTTPError("Connection refused")

            request = GenerationRequest(prompt="Test")
            with pytest.raises(ConnectionError, match="ComfyUI server is not available"):
                await imagen_client.generate(request)

    @pytest.mark.asyncio
    async def test_generate_success(self, imagen_client):
        """Test successful image generation."""
        imagen_client._available = True
        imagen_client.load_workflows()

        # Mock the prompt submission response
        prompt_response = MagicMock()
        prompt_response.status_code = 200
        prompt_response.json.return_value = {"prompt_id": "abc123"}

        # Mock the history polling response
        history_response = MagicMock()
        history_response.status_code = 200
        history_response.json.return_value = {
            "abc123": {
                "outputs": {
                    "9": {"images": [{"filename": "output.png", "subfolder": "", "type": "output"}]}
                }
            }
        }

        # Mock the image fetch response
        image_response = MagicMock()
        image_response.status_code = 200
        image_response.content = b"\x89PNG\r\n\x1a\n"

        with (
            patch.object(imagen_client._client, "post", new_callable=AsyncMock) as mock_post,
            patch.object(imagen_client._client, "get", new_callable=AsyncMock) as mock_get,
        ):
            mock_post.return_value = prompt_response
            mock_get.side_effect = [history_response, image_response]

            request = GenerationRequest(prompt="A beautiful sunset", workflow="test-workflow")
            result = await imagen_client.generate(request)

        assert isinstance(result, GenerationResult)
        assert result.image_data == b"\x89PNG\r\n\x1a\n"
        assert result.generation_time_ms >= 0  # May be 0 in fast mocked tests

    @pytest.mark.asyncio
    async def test_close(self, imagen_client):
        """Test client close."""
        with patch.object(imagen_client._client, "aclose", new_callable=AsyncMock) as mock_close:
            await imagen_client.close()
            mock_close.assert_called_once()


class TestPromptEnhancement:
    """Tests for the prompt enhancement feature."""

    @pytest.fixture
    def mock_settings(self, tmp_path):
        """Create mock settings for ImageGen client."""
        workflow_dir = tmp_path / "workflows"
        workflow_dir.mkdir()
        settings = MagicMock()
        settings.comfyui_base_url = "http://localhost:8188"
        settings.comfyui_workflow_dir = str(workflow_dir)
        settings.comfyui_workflow = "test-workflow"
        settings.imagen_auto_enhance = True
        return settings

    @pytest.fixture
    def imagen_client(self, mock_settings):
        """Create an ImageGen client with mock settings."""
        return ImageGenClient(mock_settings)

    @pytest.mark.asyncio
    async def test_enhance_prompt_success(self, imagen_client):
        """Test successful prompt enhancement via LLM."""
        from rpbot.models import ChatCompletionResponse

        mock_llm = AsyncMock()
        mock_llm.complete.return_value = ChatCompletionResponse(
            id="chatcmpl-test",
            created=1700000000,
            model="test-model",
            choices=[
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "A stunning sunset over mountains with golden light",
                    },
                    "finish_reason": "stop",
                }
            ],
        )

        result = await imagen_client.enhance_prompt(mock_llm, "sunset over mountains")

        assert result == "A stunning sunset over mountains with golden light"
        mock_llm.complete.assert_called_once()
        # Verify the template was used (contains the prompt)
        call_args = mock_llm.complete.call_args[0][0]
        user_msg = call_args.messages[0].content
        assert "sunset over mountains" in user_msg

    @pytest.mark.asyncio
    async def test_enhance_prompt_no_choices_returns_raw(self, imagen_client):
        """Test fallback to raw prompt when LLM returns no choices."""
        from rpbot.models import ChatCompletionResponse

        mock_llm = AsyncMock()
        mock_llm.complete.return_value = ChatCompletionResponse(
            id="chatcmpl-test",
            created=1700000000,
            model="test-model",
            choices=[],
        )

        result = await imagen_client.enhance_prompt(mock_llm, "raw prompt text")
        assert result == "raw prompt text"


class TestImageGenAPIEndpoints:
    """Tests for the ImageGen API endpoints."""

    @pytest.fixture
    def mock_imagen_client(self):
        """Create a mock ImageGen client."""
        mock = AsyncMock(spec=ImageGenClient)
        mock.close = AsyncMock()
        mock.list_workflows.return_value = [
            WorkflowTemplate(name="zimage-turbo", description="Fast SDXL Turbo workflow"),
            WorkflowTemplate(name="flux-dev", description="Flux development workflow"),
        ]
        return mock

    @pytest.fixture
    def client(self, mock_imagen_client):
        """Create test client with mocked ImageGen."""
        app = create_app()
        with TestClient(app) as c:
            # Mock LLM, TTS, and ImageGen clients
            app.state.llm_client = AsyncMock()
            app.state.llm_client.close = AsyncMock()
            app.state.tts_client = AsyncMock()
            app.state.tts_client.close = AsyncMock()
            app.state.imagen_client = mock_imagen_client
            yield c

    def test_get_imagen_status_available(self, client, mock_imagen_client):
        """Test ImageGen status endpoint when available."""
        mock_imagen_client.check_health = AsyncMock(return_value=True)

        response = client.get("/v1/images/status")

        assert response.status_code == 200
        data = response.json()
        assert data["available"] is True
        assert data["provider"] == "comfyui"
        assert "base_url" in data
        assert "workflows" in data

    def test_get_imagen_status_unavailable(self, client, mock_imagen_client):
        """Test ImageGen status endpoint when unavailable."""
        mock_imagen_client.check_health = AsyncMock(return_value=False)

        response = client.get("/v1/images/status")

        assert response.status_code == 200
        data = response.json()
        assert data["available"] is False

    def test_list_workflows(self, client, mock_imagen_client):
        """Test listing workflows endpoint."""
        response = client.get("/v1/images/workflows")

        assert response.status_code == 200
        data = response.json()
        assert "workflows" in data
        assert len(data["workflows"]) == 2
        assert data["workflows"][0]["name"] == "zimage-turbo"
        assert data["workflows"][1]["name"] == "flux-dev"

    def test_generate_image_success(self, client, mock_imagen_client):
        """Test successful image generation."""
        mock_imagen_client.generate = AsyncMock(
            return_value=GenerationResult(
                image_data=b"\x89PNG\r\n\x1a\n",
                prompt_used="Enhanced: A sunset over mountains",
                enhanced_prompt="Enhanced: A sunset over mountains",
                seed=42,
                workflow="zimage-turbo",
                generation_time_ms=1500,
                width=1024,
                height=1024,
            )
        )

        response = client.post(
            "/v1/images/generate",
            json={"prompt": "A sunset over mountains", "mode": "scene"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "image_base64" in data
        assert data["prompt_used"] == "Enhanced: A sunset over mountains"
        assert data["seed"] == 42
        assert data["generation_time_ms"] == 1500

    def test_generate_image_custom_mode(self, client, mock_imagen_client):
        """Test image generation with custom mode."""
        mock_imagen_client.generate = AsyncMock(
            return_value=GenerationResult(
                image_data=b"PNG",
                prompt_used="Exact custom prompt",
                seed=123,
                workflow="zimage-turbo",
                generation_time_ms=2000,
                width=512,
                height=512,
            )
        )

        response = client.post(
            "/v1/images/generate",
            json={
                "prompt": "Exact custom prompt",
                "mode": "custom",
                "width": 512,
                "height": 512,
                "enhance": False,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["width"] == 512
        assert data["height"] == 512

    def test_generate_image_with_character(self, client, mock_imagen_client):
        """Test image generation with character context."""
        mock_imagen_client.generate = AsyncMock(
            return_value=GenerationResult(
                image_data=b"PNG",
                prompt_used="Luna: Silver hair, blue eyes",
                seed=1,
                workflow="zimage-turbo",
                generation_time_ms=1000,
                width=1024,
                height=1024,
            )
        )

        response = client.post(
            "/v1/images/generate",
            json={
                "prompt": "Portrait",
                "mode": "character",
                "character_name": "Luna",
                "character_appearance": "Silver hair, blue eyes",
            },
        )

        assert response.status_code == 200
        mock_imagen_client.generate.assert_called_once()

    def test_generate_image_connection_error(self, client, mock_imagen_client):
        """Test image generation when server unavailable."""
        mock_imagen_client.generate = AsyncMock(
            side_effect=ConnectionError("ComfyUI server unavailable")
        )

        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Test"},
        )

        assert response.status_code == 503
        assert "ComfyUI server unavailable" in response.json()["detail"]

    def test_generate_image_value_error(self, client, mock_imagen_client):
        """Test image generation with invalid workflow."""
        mock_imagen_client.generate = AsyncMock(
            side_effect=ValueError("Workflow not found: invalid-workflow")
        )

        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Test", "workflow": "invalid-workflow"},
        )

        assert response.status_code == 400
        assert "Workflow not found" in response.json()["detail"]

    def test_generate_image_timeout(self, client, mock_imagen_client):
        """Test image generation timeout."""
        mock_imagen_client.generate = AsyncMock(
            side_effect=TimeoutError("Generation timed out after 120s")
        )

        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Complex scene"},
        )

        assert response.status_code == 504
        assert "timed out" in response.json()["detail"]

    def test_generate_image_generic_error(self, client, mock_imagen_client):
        """Test image generation with unexpected error."""
        mock_imagen_client.generate = AsyncMock(side_effect=RuntimeError("Unexpected CUDA error"))

        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Test"},
        )

        assert response.status_code == 500
        assert "Image generation failed" in response.json()["detail"]

    def test_generate_image_missing_prompt(self, client):
        """Test image generation without required prompt field."""
        response = client.post("/v1/images/generate", json={})

        assert response.status_code == 422  # Validation error

    def test_generate_image_invalid_mode(self, client):
        """Test image generation with invalid mode."""
        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Test", "mode": "invalid_mode"},
        )

        assert response.status_code == 422  # Validation error

    def test_generate_image_dimension_bounds(self, client, mock_imagen_client):
        """Test image generation dimension validation."""
        # Width too small
        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Test", "width": 100},
        )
        assert response.status_code == 422

        # Width too large
        response = client.post(
            "/v1/images/generate",
            json={"prompt": "Test", "width": 4096},
        )
        assert response.status_code == 422
