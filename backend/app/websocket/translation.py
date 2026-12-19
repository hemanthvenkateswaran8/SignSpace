"""Real-time translation WebSocket endpoint."""

from __future__ import annotations

import asyncio
import time

from fastapi import APIRouter, Query, Request, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from starlette.websockets import WebSocketState

from ..core.errors import NotFoundError, SignSpaceError
from ..core.logging import get_logger
from ..schemas.translation import (
    ErrorMessage,
    PongMessage,
    StatusMessage,
    client_message_adapter,
)
from ..services.auth import verify_id_token

logger = get_logger(__name__)

router = APIRouter(tags=["websocket"])


def _services(request: Request):
    return request.app.state.services


async def _send(websocket: WebSocket, message) -> None:
    await websocket.send_json(message.model_dump(mode="json"))


@router.websocket("/ws/v1/translate")
async def translate_socket(
    websocket: WebSocket,
    session_id: str = Query(min_length=1),
    token: str | None = Query(default=None),
) -> None:
    services = _services(websocket)
    try:
        state = await services.sessions.get(session_id)
    except NotFoundError:
        await websocket.close(code=4404, reason="Session not found or expired")
        return

    if token:
        try:
            verify_id_token(token)
        except SignSpaceError:
            await websocket.close(code=4401, reason="Invalid authentication token")
            return

    await websocket.accept()
    await _send(
        websocket,
        StatusMessage(
            status=state.status,  # type: ignore[arg-type]
            session_id=state.session_id,
            message="Translation socket connected",
        ),
    )

    try:
        while True:
            raw = await websocket.receive_json()
            try:
                message = client_message_adapter.validate_python(raw)
            except ValidationError:
                await _send(
                    websocket,
                    ErrorMessage(
                        code="invalid_message",
                        message="Message does not match the v1 client schema",
                    ),
                )
                continue

            if message.type == "ping":
                await _send(websocket, PongMessage())
                continue

            if message.type == "config":
                # Frame rate and quality are enforced server-side; clients may
                # suggest them but cannot bypass limits.
                continue

            if message.type == "control":
                for output in services.pipeline.control(state, message.action):
                    await _send(websocket, output)
                continue

            now = time.monotonic()
            if not services.sessions.allow_frame(state, now):
                await _send(
                    websocket,
                    ErrorMessage(
                        code="rate_limited",
                        message="Too many frames received, reducing frame rate",
                        retryable=True,
                    ),
                )
                continue

            try:
                landmark = await asyncio.to_thread(
                    services.processor.extract,
                    message.data,
                    message.sequence,
                    message.timestamp_ms,
                )
                outputs = await asyncio.to_thread(
                    services.pipeline.process_frame, state, landmark
                )
            except SignSpaceError as exc:
                await _send(
                    websocket,
                    ErrorMessage(
                        code=exc.code,
                        message=exc.message,
                        retryable=exc.retryable,
                    ),
                )
                continue
            for output in outputs:
                await _send(websocket, output)

    except WebSocketDisconnect:
        logger.info("Translation socket disconnected for session %s", state.session_id)
    except Exception as exc:
        logger.error("WebSocket failure (%s)", type(exc).__name__)
        if websocket.client_state == WebSocketState.CONNECTED:
            try:
                await _send(
                    websocket,
                    ErrorMessage(
                        code="internal_error",
                        message="An internal error interrupted translation",
                        retryable=True,
                    ),
                )
            except Exception:  # socket already closed
                pass
