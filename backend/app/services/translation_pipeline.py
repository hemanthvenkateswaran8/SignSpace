"""Shared translation pipeline used by the WebSocket endpoint.

This component never fabricates output. It requires a verified language
identifier, recogniser and sentence translator before emitting translation
events.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

from ..core.config import Settings
from ..core.errors import ModelUnavailableError
from ..ml.language_id import LanguageIdentifier
from ..ml.model_loader import ModelBundle
from ..ml.recognizer import Recognizer
from ..ml.sentence_translator import SentenceTranslator
from ..processing.landmarks import LandmarkFrame
from ..schemas.translation import (
    ErrorMessage,
    NoticeMessage,
    ServerMessage,
    StatusMessage,
    TranslationMessage,
)
from .session_manager import SessionState

LANGUAGE_NOTICE_INTERVAL = 3.0


class TranslationPipeline:
    def __init__(self, settings: Settings, models: ModelBundle) -> None:
        self.settings = settings
        self.models = models
        self.language_identifier = LanguageIdentifier(
            models.language_identifier, settings
        )
        self.recognizers = {
            language: Recognizer(language, models.recognizers[language])
            for language in ("ASL", "ISL")
        }
        self.translator = SentenceTranslator(
            models.translator, models.translator_descriptor
        )

    def control(self, state: SessionState, action: str) -> list[ServerMessage]:
        if action == "pause":
            state.status = "paused"
        elif action == "resume":
            if state.status != "stopped":
                state.status = "active"
        elif action == "stop":
            state.status = "stopped"
        elif action == "reset":
            self.reset(state)
        return [
            StatusMessage(
                status=state.status,  # type: ignore[arg-type]
                session_id=state.session_id,
                message=f"Session {action}d",
            )
        ]

    def reset(self, state: SessionState) -> None:
        state.buffer.clear()
        state.detected_language = None
        state.language_confidence = None
        state.reported_codes.clear()
        state.last_notice.clear()

    def _report_once(self, state: SessionState, code: str, message: str) -> list[ServerMessage]:
        if code in state.reported_codes:
            return []
        state.reported_codes.add(code)
        return [ErrorMessage(code=code, message=message, retryable=False)]

    def _notice(
        self, state: SessionState, code: str, message: str, now: float
    ) -> list[ServerMessage]:
        previous = state.last_notice.get(code, 0.0)
        if now - previous < LANGUAGE_NOTICE_INTERVAL:
            return []
        state.last_notice[code] = now
        return [NoticeMessage(code=code, message=message, retryable=True)]

    def process_frame(self, state: SessionState, frame: LandmarkFrame) -> list[ServerMessage]:
        if state.status != "active":
            return []
        now = time.monotonic()
        messages: list[ServerMessage] = []
        state.buffer.append(frame)

        if state.detected_language is None:
            decision = self.language_identifier.identify(
                state.buffer.size, state.buffer.features()
            )
            if decision.status == "unavailable":
                return messages + self._report_once(
                    state,
                    "model_unavailable",
                    "Language identification model is not loaded on this server",
                )
            if decision.status == "insufficient_input":
                return messages + self._notice(
                    state,
                    "insufficient_input",
                    "Keep signing so the language can be identified reliably",
                    now,
                )
            state.detected_language = decision.language
            state.language_confidence = decision.confidence
            messages.append(
                NoticeMessage(
                    code="language_detected",
                    message=f"Detected {decision.language} signing",
                    retryable=False,
                )
            )

        if not self.translator.available:
            return messages + self._report_once(
                state,
                "model_unavailable",
                "Sentence translation model is not loaded on this server",
            )
        recognizer = self.recognizers.get(state.detected_language)
        if recognizer is None or not recognizer.available:
            return messages + self._report_once(
                state,
                "model_unavailable",
                f"{state.detected_language} recognition model is not loaded on this server",
            )

        ready = state.buffer.is_full or state.buffer.at_boundary()
        if not ready:
            return messages

        features = state.buffer.features()
        try:
            tokens = recognizer.predict(features)
            text = self.translator.translate([token.label for token in tokens], state.detected_language)
        except ModelUnavailableError as exc:
            return messages + self._report_once(state, "model_unavailable", str(exc))
        except Exception as exc:  # defensive: never crash the socket on model errors
            return messages + [
                ErrorMessage(
                    code="inference_error",
                    message=f"Inference failed ({type(exc).__name__})",
                    retryable=True,
                )
            ]

        confidence = min(
            [state.language_confidence or 0.0]
            + [token.confidence for token in tokens]
            + [1.0]
        )
        messages.append(
            TranslationMessage(
                text=text,
                language=state.detected_language,  # type: ignore[arg-type]
                confidence=round(confidence, 4),
                is_final=True,
                session_status=state.status,
                sequence=frame.sequence,
                timestamp=datetime.now(timezone.utc),
            )
        )
        state.buffer.clear()
        return messages
