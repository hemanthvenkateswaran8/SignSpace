"""WebSocket message schemas (shared contract with website and mobile)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter


class ConfigMessage(BaseModel):
    type: Literal["config"] = "config"
    fps: int | None = Field(default=None, ge=1, le=30)
    jpeg_quality: int | None = Field(default=None, ge=1, le=100)
    tts_enabled: bool | None = None


class FrameMessage(BaseModel):
    type: Literal["frame"] = "frame"
    sequence: int
    timestamp_ms: int | None = None
    encoding: Literal["jpeg"] = "jpeg"
    data: str = Field(min_length=1)


class ControlMessage(BaseModel):
    type: Literal["control"] = "control"
    action: Literal["pause", "resume", "reset", "stop"]


class PingMessage(BaseModel):
    type: Literal["ping"] = "ping"


ClientMessage = Annotated[
    ConfigMessage | FrameMessage | ControlMessage | PingMessage,
    Field(discriminator="type"),
]
client_message_adapter: TypeAdapter[ClientMessage] = TypeAdapter(ClientMessage)


class StatusMessage(BaseModel):
    type: Literal["status"] = "status"
    status: Literal["active", "paused", "stopped"]
    session_id: str
    message: str | None = None


class TranslationMessage(BaseModel):
    type: Literal["translation"] = "translation"
    text: str
    language: Literal["ASL", "ISL"]
    confidence: float = Field(ge=0.0, le=1.0)
    is_final: bool
    session_status: Literal["active", "paused", "stopped"] = "active"
    sequence: int
    timestamp: datetime


class NoticeMessage(BaseModel):
    type: Literal["notice"] = "notice"
    code: str
    message: str
    retryable: bool = True


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    code: str
    message: str
    retryable: bool = False


class PongMessage(BaseModel):
    type: Literal["pong"] = "pong"


ServerMessage = StatusMessage | TranslationMessage | NoticeMessage | ErrorMessage | PongMessage
