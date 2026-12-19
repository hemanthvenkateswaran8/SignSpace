"""Sentence-level translation engine interface.

The translator is a verified model that converts recognised sign tokens into
English. If no verified translator is loaded the pipeline emits an explicit
error instead of returning token strings as if they were a translation.
"""

from __future__ import annotations

from typing import Any

from ..core.errors import ModelUnavailableError
from ..schemas.common import ServiceState


class SentenceTranslator:
    def __init__(self, model: Any, descriptor: Any) -> None:
        self.model = model
        self.descriptor = descriptor

    @property
    def available(self) -> bool:
        return getattr(self.descriptor, "status", None) == ServiceState.AVAILABLE and callable(
            getattr(self.model, "translate", None)
        )

    def translate(self, tokens: list[str], language: str) -> str:
        if not self.available:
            raise ModelUnavailableError("Sentence translation model is not loaded")
        cleaned = [token.strip() for token in tokens if token and token.strip()]
        if not cleaned:
            return ""
        try:
            result = self.model.translate(cleaned, language)
        except Exception as exc:
            raise ModelUnavailableError(
                f"Sentence translation failed ({type(exc).__name__})"
            ) from exc
        if not isinstance(result, str) or not result.strip():
            raise ModelUnavailableError("Sentence translator returned an invalid result")
        return result.strip()
