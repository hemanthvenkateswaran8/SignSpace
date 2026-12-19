"""Automatic ASL/ISL language identification.

Decisions require a minimum amount of signing and a confidence threshold. Low
confidence produces `insufficient_input`, never a guessed language.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..core.config import Settings
from ..ml.base import InferenceModel
from ..schemas.common import ServiceState

LanguageCode = Literal["ASL", "ISL"]
DecisionStatus = Literal["ready", "insufficient_input", "unavailable"]


@dataclass(slots=True)
class LanguagePrediction:
    language: LanguageCode | None
    confidence: float
    status: DecisionStatus


class LanguageIdentifier:
    def __init__(self, model: InferenceModel, settings: Settings) -> None:
        self.model = model
        self.min_frames = settings.min_language_frames
        self.threshold = settings.language_confidence_threshold

    def identify(self, frame_count: int, features: list[list[float]]) -> LanguagePrediction:
        if self.model.descriptor.status != ServiceState.AVAILABLE:
            return LanguagePrediction(None, 0.0, "unavailable")
        if frame_count < self.min_frames:
            return LanguagePrediction(None, 0.0, "insufficient_input")
        try:
            predictions = self.model.predict(features)
        except Exception:
            return LanguagePrediction(None, 0.0, "unavailable")
        if not predictions:
            return LanguagePrediction(None, 0.0, "insufficient_input")
        top = predictions[0]
        language = top.label.upper()
        if language not in ("ASL", "ISL"):
            return LanguagePrediction(None, 0.0, "unavailable")
        if top.confidence < self.threshold:
            return LanguagePrediction(None, top.confidence, "insufficient_input")
        return LanguagePrediction(language, top.confidence, "ready")  # type: ignore[arg-type]
