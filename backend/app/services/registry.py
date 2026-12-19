"""Application service container, built once at startup."""

from __future__ import annotations

from dataclasses import dataclass

from ..core.config import Settings, get_settings
from ..core.logging import get_logger
from ..ml.model_loader import ModelBundle, load_models
from ..processing.frame_processor import FrameProcessor
from .database import init_database
from .session_manager import SessionManager
from .translation_pipeline import TranslationPipeline

logger = get_logger(__name__)


@dataclass(slots=True)
class Services:
    settings: Settings
    models: ModelBundle
    processor: FrameProcessor
    sessions: SessionManager
    pipeline: TranslationPipeline
    database_ready: bool

    @classmethod
    def build(cls, settings: Settings | None = None) -> "Services":
        settings = settings or get_settings()
        database_ready = init_database(settings)
        models = load_models(settings)
        processor = FrameProcessor(settings)
        sessions = SessionManager(settings)
        pipeline = TranslationPipeline(settings, models)
        processor_available, reason = processor.availability()
        if not processor_available:
            logger.warning("Frame processing unavailable: %s", reason)
        return cls(
            settings=settings,
            models=models,
            processor=processor,
            sessions=sessions,
            pipeline=pipeline,
            database_ready=database_ready,
        )
