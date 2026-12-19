"""Firebase Authentication integration.

No simulated or anonymous user identities are created. If Firebase is not
configured, protected endpoints return 503 instead of granting access.
"""

from __future__ import annotations

import os
from typing import Any

from fastapi import Header

from ..core.config import Settings, get_settings
from ..core.errors import AuthenticationError, ServiceUnavailableError
from ..core.logging import get_logger

logger = get_logger(__name__)

_firebase_app: Any = None
_firebase_error: str | None = None


def is_firebase_configured(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool(
        settings.firebase_project_id
        or settings.firebase_credentials_path
        or os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
    )


def _get_firebase_app(settings: Settings) -> Any:
    global _firebase_app, _firebase_error
    if _firebase_app is not None:
        return _firebase_app
    if _firebase_error is not None:
        return None
    try:
        import firebase_admin  # type: ignore[import-not-found]
        from firebase_admin import credentials  # type: ignore[import-not-found]
    except ImportError:
        _firebase_error = "firebase-admin package is not installed"
        return None
    try:
        if settings.firebase_credentials_path and os.path.isfile(
            settings.firebase_credentials_path
        ):
            cred = credentials.Certificate(settings.firebase_credentials_path)
        else:
            cred = credentials.ApplicationDefault()
        options: dict[str, str] = {}
        if settings.firebase_project_id:
            options["projectId"] = settings.firebase_project_id
        _firebase_app = firebase_admin.initialize_app(cred, options or None)
        return _firebase_app
    except Exception as exc:
        _firebase_error = f"initialization failed ({type(exc).__name__})"
        logger.warning("Firebase Admin initialization failed: %s", _firebase_error)
        return None


def verify_id_token(token: str) -> str:
    """Verify a Firebase ID token and return its UID."""
    settings = get_settings()
    if not is_firebase_configured(settings):
        raise ServiceUnavailableError(
            "auth_unavailable", "Firebase Authentication is not configured on this server"
        )
    app = _get_firebase_app(settings)
    if app is None:
        raise ServiceUnavailableError(
            "auth_unavailable",
            "Firebase Authentication cannot be initialised on this server",
        )
    try:
        from firebase_admin import auth  # type: ignore[import-not-found]

        decoded = auth.verify_id_token(token, app=app)
        uid = decoded.get("uid")
        if not isinstance(uid, str) or not uid:
            raise AuthenticationError()
        return uid
    except AuthenticationError:
        raise
    except Exception:
        raise AuthenticationError("The supplied authentication token is invalid or expired")


def require_user_id(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str:
    """FastAPI dependency extracting and verifying a Bearer ID token."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthenticationError("A Bearer Firebase ID token is required")
    token = authorization[7:].strip()
    if not token:
        raise AuthenticationError("A Bearer Firebase ID token is required")
    return verify_id_token(token)
