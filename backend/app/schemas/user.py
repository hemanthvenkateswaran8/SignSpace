"""User settings and history schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class SettingsResponse(BaseModel):
    tts_enabled: bool = False
    tts_voice: str = "en-US"
    save_history: bool = False
    show_confidence: bool = True


class SettingsUpdate(BaseModel):
    tts_enabled: bool | None = None
    tts_voice: str | None = Field(default=None, max_length=100)
    save_history: bool | None = None
    show_confidence: bool | None = None


class HistoryCreate(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: Literal["ASL", "ISL"]
    confidence: float = Field(ge=0.0, le=1.0)
    session_id: str | None = Field(default=None, max_length=36)


class HistoryItem(BaseModel):
    id: str
    text: str
    language: Literal["ASL", "ISL"]
    confidence: float
    created_at: datetime
    session_id: str | None = None
