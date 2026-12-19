"""Translation session schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

LanguageMode = Literal["auto", "ASL", "ISL"]
SessionStatus = Literal["active", "paused", "stopped", "expired"]


class SessionCreate(BaseModel):
    language_mode: LanguageMode = "auto"
    tts_enabled: bool = False


class SessionResponse(BaseModel):
    session_id: str
    language_mode: LanguageMode
    status: SessionStatus
    created_at: datetime
    expires_at: datetime
    detected_language: Literal["ASL", "ISL"] | None = None
    note: str | None = None
