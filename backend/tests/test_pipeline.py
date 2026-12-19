"""Pipeline unit tests using explicit fake model adapters for control flow.

These fakes test routing logic only. Their outputs never reach the shipped
runtime: the real loader substitutes UnavailableModel until a checkpoint is
verified.
"""

from __future__ import annotations

from pathlib import Path

from app.core.config import Settings
from app.ml.base import InferenceModel, Prediction
from app.ml.language_id import LanguageIdentifier
from app.ml.model_loader import ModelBundle
from app.ml.recognizer import Recognizer
from app.ml.sentence_translator import SentenceTranslator
from app.schemas.common import ModelDescriptor, ServiceState
from app.schemas.translation import TranslationMessage
from app.services.session_manager import SessionState
from app.services.translation_pipeline import TranslationPipeline
from app.processing.landmarks import LandmarkFrame


class DummyModel(InferenceModel):
    def __init__(self, labels, descriptor_id) -> None:
        descriptor = ModelDescriptor(
            id=descriptor_id,
            role="dummy",
            status=ServiceState.AVAILABLE,
            vocabulary_size=len(labels),
        )
        super().__init__(descriptor)
        self.labels = labels

    def predict(self, features):
        assert features and len(features[0]) == 462
        return [Prediction(label=self.labels[0], confidence=0.95)]


class DummyTranslator:
    def translate(self, tokens, language):
        assert language in {"ASL", "ISL"}
        return " ".join(tokens).capitalize() + "."


def _settings() -> Settings:
    return Settings(
        min_language_frames=2,
        language_confidence_threshold=0.6,
        model_registry_path=Path("ai_models/model_registry.json"),
    )


def _bundle() -> ModelBundle:
    lid = DummyModel(["ASL"], "lid")
    asl = DummyModel(["HELLO"], "asl")
    isl = DummyModel(["NAMSTE"], "isl")
    return ModelBundle(
        language_identifier=lid,
        recognizers={"ASL": asl, "ISL": isl},
        translator=DummyTranslator(),
        language_descriptor=lid.descriptor,
        recognizer_descriptors=[asl.descriptor, isl.descriptor],
        translator_descriptor=asl.descriptor,
    )


def _session() -> SessionState:
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    return SessionState(
        session_id="test",
        language_mode="auto",
        tts_enabled=False,
        created_at=now,
        expires_at=now + timedelta(hours=1),
    )


def test_auto_routing_emits_translation_only_with_verified_pipeline():
    pipeline = TranslationPipeline(_settings(), _bundle())
    state = _session()
    outputs = []
    for sequence in range(20):
        frame = LandmarkFrame(sequence=sequence, timestamp_ms=sequence)
        outputs.extend(pipeline.process_frame(state, frame))
    translations = [event for event in outputs if isinstance(event, TranslationMessage)]
    assert translations, "Expected a translation after boundary detection"
    assert translations[-1].language == "ASL"
    assert translations[-1].confidence > 0.6
    assert translations[-1].is_final is True


def test_language_identifier_abstains_without_enough_frames():
    identifier = LanguageIdentifier(DummyModel(["ASL"], "lid"), _settings())
    decision = identifier.identify(1, [[0.0] * 462])
    assert decision.status == "insufficient_input"
    assert decision.language is None
