"""Database engine, ORM models and session dependency.

Only user profiles, preferences and text-only translation history are stored.
Camera frames, video and biometric landmarks are never written to the database.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterator

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    String,
    create_engine,
)
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from ..core.config import Settings
from ..core.errors import ServiceUnavailableError
from ..core.logging import get_logger

logger = get_logger(__name__)

Base = declarative_base()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(255), primary_key=True)  # Firebase UID
    email = Column(String(320), nullable=True)
    display_name = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class UserSettings(Base):
    __tablename__ = "user_settings"

    user_id = Column(
        String(255), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    tts_enabled = Column(Boolean, default=False, nullable=False)
    tts_voice = Column(String(100), default="en-US", nullable=False)
    save_history = Column(Boolean, default=False, nullable=False)
    show_confidence = Column(Boolean, default=True, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class HistoryEntry(Base):
    __tablename__ = "translation_history"

    id = Column(String(36), primary_key=True)
    user_id = Column(
        String(255), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    session_id = Column(String(36), nullable=True)
    text = Column(String(4000), nullable=False)
    language = Column(String(2), nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


_engine = None
_SessionLocal: sessionmaker[Session] | None = None


def init_database(settings: Settings) -> bool:
    """Create the engine and tables. Returns False if the database is unusable."""
    global _engine, _SessionLocal
    if not settings.database_enabled:
        logger.warning("Database is disabled by configuration")
        return False
    try:
        url = settings.database_url
        kwargs: dict = {"pool_pre_ping": True, "future": True}
        if url.startswith("sqlite"):
            from pathlib import Path

            path_part = url.split("///", 1)[-1]
            if path_part and path_part != ":memory:":
                Path(path_part).expanduser().parent.mkdir(parents=True, exist_ok=True)
            kwargs["connect_args"] = {"check_same_thread": False}
        _engine = create_engine(url, **kwargs)
        Base.metadata.create_all(_engine)
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
        logger.info("Database initialised")
        return True
    except Exception as exc:  # driver missing, bad URL, no permissions, ...
        logger.error("Database unavailable: %s", type(exc).__name__)
        _engine = None
        _SessionLocal = None
        return False


def database_available() -> bool:
    return _SessionLocal is not None


def get_db() -> Iterator[Session]:
    if _SessionLocal is None:
        raise ServiceUnavailableError(
            "database_unavailable", "Database service is not configured or unavailable"
        )
    with _SessionLocal() as db:
        try:
            yield db
        finally:
            db.close()


def close_database() -> None:
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None
