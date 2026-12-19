"""Structured error types shared by REST and WebSocket handlers."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SignSpaceError(Exception):
    code: str
    message: str
    status_code: int = 400
    retryable: bool = False
    details: dict = field(default_factory=dict)

    def __str__(self) -> str:  # pragma: no cover - trivial
        return f"{self.code}: {self.message}"


class NotFoundError(SignSpaceError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__("not_found", message, status_code=404)


class AuthenticationError(SignSpaceError):
    def __init__(self, message: str = "Valid authentication required") -> None:
        super().__init__("unauthorized", message, status_code=401)


class ServiceUnavailableError(SignSpaceError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message, status_code=503, retryable=True)


class ProcessingUnavailableError(ServiceUnavailableError):
    def __init__(self, message: str = "Video processing dependencies are not installed") -> None:
        super().__init__("processing_unavailable", message)


class ModelUnavailableError(ServiceUnavailableError):
    def __init__(self, message: str = "No verified recognition model is loaded") -> None:
        super().__init__("model_unavailable", message)


class InvalidFrameError(SignSpaceError):
    def __init__(self, message: str) -> None:
        super().__init__("invalid_frame", message, status_code=400)


class RateLimitError(SignSpaceError):
    def __init__(self, message: str = "Too many frames received") -> None:
        super().__init__("rate_limited", message, status_code=429, retryable=True)
