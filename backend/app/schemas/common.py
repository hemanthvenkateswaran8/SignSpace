"""Common response schemas."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class ServiceState(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    timestamp: datetime
    services: dict[str, ServiceState]


class ModelDescriptor(BaseModel):
    id: str
    language: Literal["ASL", "ISL", "UNIFIED"] | None = None
    role: str
    status: ServiceState
    architecture: str | None = None
    checkpoint: str | None = None
    reason: str | None = None
    quality_verified: bool = False
    vocabulary_size: int = 0


class ModelsResponse(BaseModel):
    language_identification: ModelDescriptor
    recognizers: list[ModelDescriptor]
    translator: ModelDescriptor
    note: str = (
        "unavailable means no checkpoint passed the compatibility smoke test; "
        "the service will not produce recognition output in that state"
    )


class ErrorResponse(BaseModel):
    error: str
    message: str
    retryable: bool = False
    details: dict = Field(default_factory=dict)
