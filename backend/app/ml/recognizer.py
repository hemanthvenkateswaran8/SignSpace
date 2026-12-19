"""Language-specific sign recognisers."""

from __future__ import annotations

from dataclasses import dataclass

from ..core.errors import ModelUnavailableError
from .base import InferenceModel


@dataclass(slots=True)
class TokenPrediction:
    label: str
    confidence: float


class Recognizer:
    def __init__(self, language: str, model: InferenceModel) -> None:
        self.language = language
        self.model = model

    @property
    def available(self) -> bool:
        return self.model.available

    def predict(self, features: list[list[float]]) -> list[TokenPrediction]:
        if not self.available:
            raise ModelUnavailableError(f"{self.language} recogniser is not loaded")
        predictions = self.model.predict(features)
        return [
            TokenPrediction(label=item.label, confidence=item.confidence)
            for item in predictions
            if item.label
        ]
