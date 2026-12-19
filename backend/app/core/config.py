"""Central configuration for SignSpace.

All secrets and deployment-specific values come from environment variables.
Nothing in this module logs or exposes credentials.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_PROJECT_ROOT = _BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    project_name: str = "SignSpace"
    version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    environment: str = "development"

    # Database. SQLite is only for local development; use PostgreSQL in deployment.
    database_url: str = f"sqlite:///{_BACKEND_DIR / 'data' / 'signspace.db'}"
    database_enabled: bool = True

    # Authentication. Firebase Admin verifies ID tokens; no tokens are accepted
    # when it is not configured. This is intentional: no simulated auth.
    auth_required: bool = True
    firebase_project_id: str | None = None
    firebase_credentials_path: str | None = None

    # Model assets. Each checkpoint must pass a compatibility smoke test before
    # the registry will mark it available (see ai_models/README.md).
    model_registry_path: Path = _PROJECT_ROOT / "ai_models" / "model_registry.json"
    mediapipe_assets_dir: Path = (
        _PROJECT_ROOT / "ai_models" / "Unified" / "mediapipe"
    )
    allow_explicit_language: bool = False

    # Streaming limits.
    session_ttl_seconds: int = 3600
    max_frame_bytes: int = 512_000
    max_frames_per_second: int = 15
    min_language_frames: int = 45
    language_confidence_threshold: float = 0.65
    window_size: int = 90

    # History is text-only. Video frames are never persisted.
    max_history_items: int = 500

    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
