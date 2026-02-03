"""Lorebook management endpoints.

Provides discovery, retrieval, upload, update, and deletion of standalone
lorebook/world info files stored as JSON on disk.  Files use the SillyTavern
native world info format for direct interoperability.

Endpoints:

- ``GET /lore`` — list all available lorebooks
- ``GET /lore/{lore_id}`` — fetch a specific lorebook with all entries
- ``POST /lore/upload`` — upload a lorebook JSON file
- ``PUT /lore/{lore_id}`` — replace a lorebook's content
- ``DELETE /lore/{lore_id}`` — delete a lorebook
"""

import logging

from fastapi import APIRouter, HTTPException, Request, UploadFile

from rpbot.lore import LoreDetail, LoreStore, LoreSummary

logger = logging.getLogger("rpbot.api.lore")
user_logger = logging.getLogger("rpbot.user")

router = APIRouter(tags=["lore"])


def _get_lore_store(request: Request) -> LoreStore:
    """Retrieve the LoreStore from app state."""
    store = getattr(request.app.state, "lore_store", None)
    if store is None:
        raise HTTPException(status_code=500, detail="Lore store not available.")
    return store


@router.get("/lore", response_model=list[LoreSummary])
async def list_lorebooks(request: Request) -> list[LoreSummary]:
    """List all available lorebooks.

    Scans the lore directory for JSON lorebook files and returns a summary
    of each (id, uuid, name, entry count).
    """
    logger.debug("GET /lore requested")
    store = _get_lore_store(request)
    lorebooks = store.list_lorebooks()
    user_logger.info(
        "Lorebooks listed: %d [%s]",
        len(lorebooks),
        ", ".join(lb.id for lb in lorebooks),
    )
    return lorebooks


@router.get("/lore/{lore_id}", response_model=LoreDetail)
async def get_lorebook(lore_id: str, request: Request) -> LoreDetail:
    """Fetch a specific lorebook by ID.

    The lorebook ID corresponds to the filename stem (without extension).
    Returns the full lorebook data including all entries.
    """
    logger.debug("GET /lore/%s requested", lore_id)
    store = _get_lore_store(request)
    try:
        detail = store.get_lorebook(lore_id)
        user_logger.info(
            "Lorebook detail: id=%s, entries=%d",
            detail.id,
            len(detail.entries),
        )
        return detail
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Lorebook '{lore_id}' not found.",
        ) from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None


@router.post("/lore/upload", response_model=LoreSummary, status_code=201)
async def upload_lorebook(file: UploadFile, request: Request) -> LoreSummary:
    """Upload a lorebook JSON file.

    The file is validated as a parseable lorebook before saving.
    The lorebook ID is derived from the filename stem.
    """
    if not file.filename:
        raise HTTPException(status_code=422, detail="Filename is required.")

    logger.info("POST /lore/upload — filename=%s", file.filename)
    store = _get_lore_store(request)

    content = await file.read()
    if not content:
        raise HTTPException(status_code=422, detail="Empty file.")

    try:
        lore_id = store.save_lorebook(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    # Return the summary of the newly saved lorebook
    try:
        detail = store.get_lorebook(lore_id)
    except (KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Lorebook saved but failed to read back: {exc}",
        ) from None

    summary = LoreSummary(
        id=detail.id,
        uuid=detail.uuid,
        name=detail.name,
        entry_count=len(detail.entries),
    )
    user_logger.info(
        "Lorebook uploaded: id=%s, uuid=%s, entries=%d",
        summary.id,
        summary.uuid,
        summary.entry_count,
    )
    return summary


@router.put("/lore/{lore_id}", response_model=LoreDetail)
async def replace_lorebook(lore_id: str, request: Request) -> LoreDetail:
    """Replace a lorebook's content.

    Reads the raw request body as the new lorebook JSON content.
    """
    logger.info("PUT /lore/%s requested", lore_id)
    store = _get_lore_store(request)

    content = await request.body()
    if not content:
        raise HTTPException(status_code=422, detail="Empty body.")

    try:
        store.replace_lorebook(lore_id, content)
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Lorebook '{lore_id}' not found.",
        ) from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    updated = store.get_lorebook(lore_id)
    user_logger.info(
        "Lorebook replaced: id=%s, entries=%d",
        updated.id,
        len(updated.entries),
    )
    return updated


@router.delete("/lore/{lore_id}")
async def delete_lorebook(lore_id: str, request: Request) -> dict[str, str]:
    """Delete a lorebook file from disk."""
    logger.info("DELETE /lore/%s requested", lore_id)
    store = _get_lore_store(request)

    if not store.delete_lorebook(lore_id):
        raise HTTPException(
            status_code=404,
            detail=f"Lorebook '{lore_id}' not found.",
        )

    user_logger.info("Lorebook deleted: id=%s", lore_id)
    return {"status": "deleted", "id": lore_id}
