"""In-memory translation session lifecycle.

Sessions hold only transient landmark windows; no video is stored. A single
process is assumed for in-memory session state (see deployment documentation).
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from ..core.config import Settings
from ..core.errors import NotFoundError
from ..processing.buffer import LandmarkWindow
from ..schemas.session import SessionResponse, SessionStatus


@dataclass(slots=True)
class SessionState:
    session_id: str
    language_mode: str
    tts_enabled: bool
    created_at: datetime
    expires_at: datetime
    status: SessionStatus = "active"
    detected_language: str | None = None
    language_confidence: float | None = None
    buffer: LandmarkWindow = field(default_factory=LandmarkWindow)
    reported_codes: set[str] = field(default_factory=set)
    last_notice: dict[str, float] = field(default_factory=dict)
    frame_times: list[float] = field(default_factory=list)

    def response(self) -> SessionResponse:
        return SessionResponse(
            session_id=self.session_id,
            language_mode=self.language_mode,  # type: ignore[arg-type]
            status=self.status,
            created_at=self.created_at,
            expires_at=self.expires_at,
            detected_language=self.detected_language,  # type: ignore[arg-type]
        )


class SessionManager:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._sessions: dict[str, SessionState] = {}
        self._lock = asyncio.Lock()

    async def create(self, language_mode: str, tts_enabled: bool) -> SessionState:
        now = datetime.now(timezone.utc)
        state = SessionState(
            session_id=str(uuid.uuid4()),
            language_mode=language_mode,
            tts_enabled=tts_enabled,
            created_at=now,
            expires_at=now + timedelta(seconds=self.settings.session_ttl_seconds),
        )
        async with self._lock:
            self._sessions[state.session_id] = state
        return state

    async def get(self, session_id: str) -> SessionState:
        async with self._lock:
            state = self._sessions.get(session_id)
            if state is None:
                raise NotFoundError("Translation session not found")
            if datetime.now(timezone.utc) >= state.expires_at:
                state.status = "expired"
                self._sessions.pop(session_id, None)
                raise NotFoundError("Translation session has expired")
            return state

    async def delete(self, session_id: str) -> None:
        async with self._lock:
            if self._sessions.pop(session_id, None) is None:
                raise NotFoundError("Translation session not found")

    async def cleanup_expired(self) -> int:
        now = datetime.now(timezone.utc)
        async with self._lock:
            expired = [key for key, value in self._sessions.items() if now >= value.expires_at]
            for key in expired:
                self._sessions.pop(key, None)
            return len(expired)

    def reset(self, state: SessionState) -> None:
        state.buffer.clear()
        state.detected_language = None
        state.language_confidence = None
        state.reported_codes.clear()
        state.last_notice.clear()

    def allow_frame(self, state: SessionState, now: float) -> bool:
        window = state.frame_times
        cutoff = now - 1.0
        state.frame_times = [t for t in window if t >= cutoff]
        if len(state.frame_times) >= self.settings.max_frames_per_second:
            return False
        state.frame_times.append(now)
        return True
