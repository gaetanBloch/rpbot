"""System prompt management endpoints.

Provides CRUD operations for reusable system prompts stored as JSON files.

Endpoints:

- ``GET /system-prompts`` — list all system prompts
- ``GET /system-prompts/{prompt_id}`` — get a system prompt by ID
- ``POST /system-prompts`` — create a new system prompt
- ``PUT /system-prompts/{prompt_id}`` — update an existing system prompt
- ``DELETE /system-prompts/{prompt_id}`` — delete a system prompt
"""

import logging
import re

from fastapi import APIRouter, HTTPException, Request

from rpbot.systemprompts import (
    SystemPrompt,
    SystemPromptCreate,
    SystemPromptStore,
    SystemPromptSummary,
)

logger = logging.getLogger("rpbot.api.systemprompts")

router = APIRouter(tags=["system-prompts"])


def _get_store(request: Request) -> SystemPromptStore:
    """Retrieve the SystemPromptStore from app state."""
    store = getattr(request.app.state, "system_prompt_store", None)
    if store is None:
        raise HTTPException(status_code=500, detail="System prompt store not available.")
    return store


def _slugify(name: str) -> str:
    """Convert a name to a filesystem-safe ID."""
    s = name.lower().strip()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    return s.strip("-")[:80] or "prompt"


@router.get("/system-prompts", response_model=list[SystemPromptSummary])
async def list_system_prompts(request: Request) -> list[SystemPromptSummary]:
    """List all available system prompts."""
    store = _get_store(request)
    return store.list_prompts()


@router.get("/system-prompts/{prompt_id}", response_model=SystemPrompt)
async def get_system_prompt(prompt_id: str, request: Request) -> SystemPrompt:
    """Get a system prompt by ID."""
    store = _get_store(request)
    try:
        return store.get_prompt(prompt_id)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"System prompt '{prompt_id}' not found.",
        ) from None


@router.post("/system-prompts", response_model=SystemPrompt, status_code=201)
async def create_system_prompt(body: SystemPromptCreate, request: Request) -> SystemPrompt:
    """Create a new system prompt."""
    store = _get_store(request)
    prompt_id = _slugify(body.name)

    # Check for ID collision
    try:
        store.get_prompt(prompt_id)
        raise HTTPException(
            status_code=409,
            detail=f"System prompt '{prompt_id}' already exists. Use PUT to update.",
        )
    except KeyError:
        pass

    prompt = store.save_prompt(prompt_id, body.name, body.content)
    logger.info("Created system prompt: id=%s, name=%s", prompt_id, body.name)
    return prompt


@router.put("/system-prompts/{prompt_id}", response_model=SystemPrompt)
async def update_system_prompt(
    prompt_id: str, body: SystemPromptCreate, request: Request
) -> SystemPrompt:
    """Update an existing system prompt."""
    store = _get_store(request)
    try:
        store.get_prompt(prompt_id)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"System prompt '{prompt_id}' not found.",
        ) from None

    prompt = store.save_prompt(prompt_id, body.name, body.content)
    logger.info("Updated system prompt: id=%s, name=%s", prompt_id, body.name)
    return prompt


@router.delete("/system-prompts/{prompt_id}")
async def delete_system_prompt(prompt_id: str, request: Request) -> dict[str, str]:
    """Delete a system prompt."""
    store = _get_store(request)
    if not store.delete_prompt(prompt_id):
        raise HTTPException(
            status_code=404,
            detail=f"System prompt '{prompt_id}' not found.",
        )
    return {"status": "deleted", "id": prompt_id}
