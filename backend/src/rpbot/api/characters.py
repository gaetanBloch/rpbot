"""Character management endpoints.

Provides discovery, retrieval, and upload of server-side character
definitions stored as PNG or JSON files on disk.  Character files use the
SillyTavern character card format (V2/V3).  All responses include a
deterministic ``uuid`` field for each character.

Endpoints:

- ``GET /characters`` — list all available characters (with UUIDs)
- ``GET /characters/{character_id}`` — fetch a specific character's full data
- ``POST /characters/upload`` — upload a PNG or JSON character file
"""

import logging

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

from rpbot.characters import CharacterDetail, CharacterStore, CharacterSummary

logger = logging.getLogger("rpbot.api.characters")
user_logger = logging.getLogger("rpbot.user")

router = APIRouter(tags=["characters"])


def _get_character_store(request: Request) -> CharacterStore:
    """Retrieve the CharacterStore from app state."""
    return request.app.state.character_store


@router.get("/characters", response_model=list[CharacterSummary])
async def list_characters(request: Request) -> list[CharacterSummary]:
    """List all available characters.

    Scans the characters directory for PNG and JSON character card files
    and returns a summary of each (name, tags, creator, file format).
    """
    logger.debug("GET /characters requested")
    store = _get_character_store(request)
    characters = store.list_characters()
    user_logger.info(
        "Characters listed: %d [%s]",
        len(characters),
        ", ".join(c.name for c in characters),
    )
    return characters


@router.get("/characters/{character_id}", response_model=CharacterDetail)
async def get_character(character_id: str, request: Request) -> CharacterDetail:
    """Fetch a specific character by ID.

    The character ID corresponds to the filename stem (without extension).
    Returns the full character card data including spec version and all fields.
    """
    logger.debug("GET /characters/%s requested", character_id)
    store = _get_character_store(request)
    try:
        detail = store.get_character(character_id)
        user_logger.info(
            "Character detail: id=%s, name=%s, spec=%s",
            detail.id,
            detail.data.get("name", "?"),
            detail.spec,
        )
        return detail
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Character '{character_id}' not found.",
        ) from None
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"Failed to parse character '{character_id}': {exc}",
        ) from None


@router.get("/characters/{character_id}/avatar")
async def get_character_avatar(character_id: str, request: Request):
    """Serve the character's avatar image.

    Only available for characters stored as PNG files.  Returns the raw
    PNG image with appropriate content-type headers and caching.
    """
    store = _get_character_store(request)
    store._ensure_fresh()
    path = store._index.get(character_id)
    if not path or path.suffix.lower() != ".png":
        raise HTTPException(
            status_code=404,
            detail=f"No avatar for character '{character_id}'.",
        ) from None
    return FileResponse(
        path,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.post("/characters/upload", response_model=CharacterSummary, status_code=201)
async def upload_character(file: UploadFile, request: Request) -> CharacterSummary:
    """Upload a character card file (PNG or JSON).

    The file is validated as a parseable character card before saving.
    The character ID is derived from the filename stem.

    Accepts:
        - PNG files with embedded character card data in a tEXt chunk
        - JSON files containing a SillyTavern character card object
    """
    if not file.filename:
        raise HTTPException(status_code=422, detail="Filename is required.")

    logger.info("POST /characters/upload — filename=%s", file.filename)
    store = _get_character_store(request)

    content = await file.read()
    if not content:
        raise HTTPException(status_code=422, detail="Empty file.")

    try:
        character_id = store.save_character(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    # Return the summary of the newly saved character
    try:
        detail = store.get_character(character_id)
    except (KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Character saved but failed to read back: {exc}",
        ) from None

    summary = CharacterSummary(
        id=detail.id,
        uuid=detail.uuid,
        name=detail.data.get("name", character_id),
        filename=detail.filename,
        file_format=detail.file_format,
        tags=detail.data.get("tags", []),
        creator=detail.data.get("creator", ""),
    )
    user_logger.info(
        "Character uploaded: id=%s, name=%s, uuid=%s, format=%s, tags=%s",
        summary.id,
        summary.name,
        summary.uuid,
        summary.file_format,
        summary.tags,
    )
    return summary
