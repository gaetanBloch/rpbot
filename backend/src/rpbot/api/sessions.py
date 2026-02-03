"""Session management endpoints.

Provides listing, retrieval, update, and deletion of in-memory conversation
sessions.  Sessions are auto-created when chatting with a character and track
conversation history across requests.

Endpoints:

- ``GET /v1/sessions`` — list all sessions (optional ``?character_uuid=`` filter)
- ``GET /v1/sessions/{session_id}`` — get session detail (messages, metadata)
- ``PATCH /v1/sessions/{session_id}`` — update session fields (e.g. user_name)
- ``DELETE /v1/sessions/{session_id}`` — delete a session
"""

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from rpbot.sessions import Session, SessionManager, SessionSummary

logger = logging.getLogger("rpbot.api.sessions")
user_logger = logging.getLogger("rpbot.user")

router = APIRouter(prefix="/v1/sessions", tags=["sessions"])


def _get_session_manager(request: Request) -> SessionManager:
    """Retrieve the SessionManager from app state."""
    manager = getattr(request.app.state, "session_manager", None)
    if manager is None:
        raise HTTPException(status_code=500, detail="Session manager not available.")
    return manager


@router.get("", response_model=list[SessionSummary])
async def list_sessions(
    request: Request,
    character_uuid: str | None = None,
) -> list[SessionSummary]:
    """List all active sessions.

    Optionally filter by character UUID using the ``character_uuid``
    query parameter.
    """
    logger.debug("GET /v1/sessions requested (character_uuid=%s)", character_uuid)
    manager = _get_session_manager(request)
    sessions = manager.list_sessions(character_uuid=character_uuid)
    user_logger.info(
        "Sessions listed: %d [%s]",
        len(sessions),
        ", ".join(f"{s.character_id}/{s.user_name} ({s.message_count} msgs)" for s in sessions),
    )
    return sessions


@router.get("/{session_id}", response_model=Session)
async def get_session(session_id: str, request: Request) -> Session:
    """Get full session details including message history."""
    logger.debug("GET /v1/sessions/%s requested", session_id)
    manager = _get_session_manager(request)

    session = manager.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )
    last_msg = session.messages[-1].content[:100] if session.messages else "(empty)"
    user_logger.info(
        "Session detail: id=%s, character=%s, user=%s, messages=%d, last=%s",
        session.id[:8],
        session.character_id,
        session.user_name,
        len(session.messages),
        last_msg,
    )
    return session


class SessionUpdate(BaseModel):
    """Request body for updating session fields."""

    user_name: str | None = None


class MessageEdit(BaseModel):
    """Request body for editing a single message in a session."""

    message_index: int
    content: str


@router.patch("/{session_id}", response_model=SessionSummary)
async def update_session(session_id: str, body: SessionUpdate, request: Request) -> SessionSummary:
    """Update mutable session fields (currently: user_name)."""
    logger.info("PATCH /v1/sessions/%s requested", session_id)
    manager = _get_session_manager(request)

    session = manager.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )

    if body.user_name is not None:
        manager.update_user_name(session_id, body.user_name)

    return SessionSummary(
        id=session.id,
        character_id=session.character_id,
        character_uuid=session.character_uuid,
        user_name=session.user_name,
        message_count=len(session.messages),
        created_at=session.created_at,
        last_active=session.last_active,
    )


@router.put("/{session_id}/messages", response_model=dict[str, str])
async def edit_session_message(
    session_id: str, body: MessageEdit, request: Request
) -> dict[str, str]:
    """Edit a specific message in a session's conversation history."""
    logger.info("PUT /v1/sessions/%s/messages — index=%d", session_id, body.message_index)
    manager = _get_session_manager(request)

    result = manager.edit_message(session_id, body.message_index, body.content)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found or message index out of range.",
        )
    return {"status": "updated", "message_index": str(body.message_index)}


@router.delete("/{session_id}")
async def delete_session(session_id: str, request: Request) -> dict[str, str]:
    """Delete a session and its conversation history."""
    logger.info("DELETE /v1/sessions/%s requested", session_id)
    manager = _get_session_manager(request)

    # Capture info before deletion for logging
    session = manager.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )
    char_id = session.character_id
    user_name = session.user_name
    msg_count = len(session.messages)

    manager.delete(session_id)
    user_logger.info(
        "Session deleted: id=%s, character=%s, user=%s, messages=%d",
        session_id[:8],
        char_id,
        user_name,
        msg_count,
    )
    return {"status": "deleted", "id": session_id}
