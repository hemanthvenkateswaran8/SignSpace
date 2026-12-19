"""Translation session management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response, status

from ...core.errors import SignSpaceError
from ...schemas.session import SessionCreate, SessionResponse

router = APIRouter(tags=["sessions"])


def _services(request: Request):
    return request.app.state.services


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(request: Request, payload: SessionCreate) -> SessionResponse:
    services = _services(request)
    if payload.language_mode != "auto" and not services.settings.allow_explicit_language:
        raise SignSpaceError(
            "explicit_language_disabled",
            "Manual language selection is disabled; use language_mode 'auto'",
            status_code=403,
        )
    session = await services.sessions.create(payload.language_mode, payload.tts_enabled)
    return session.response()


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str, request: Request) -> SessionResponse:
    session = await _services(request).sessions.get(session_id)
    return session.response()


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: str, request: Request) -> Response:
    await _services(request).sessions.delete(session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
