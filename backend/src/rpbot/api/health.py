"""Health check and server defaults endpoints.

Provides ``GET /health`` for service status and ``GET /v1/defaults`` for
client-visible server configuration (default system prompt, max tokens, etc.).
"""

import logging

from fastapi import APIRouter, Request

logger = logging.getLogger("rpbot.api.health")

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    """Return service health status.

    Returns:
        A dict with a single ``status`` key. Value is ``"ok"`` when healthy.
    """
    logger.debug("Health check requested")
    return {"status": "ok"}


@router.get("/v1/defaults")
async def get_defaults(request: Request) -> dict:
    """Return server default configuration values for client display.

    Exposes the default system prompt and max tokens so the UI can
    pre-populate settings fields without hardcoding values.
    """
    settings = getattr(request.app.state, "_settings", None)
    return {
        "default_system_prompt": settings.default_system_prompt if settings else "",
        "llm_max_tokens": settings.llm_max_tokens if settings else 2048,
    }
