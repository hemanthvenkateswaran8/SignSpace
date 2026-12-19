"""Authenticated user settings and text-only translation history."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Request, Response, status

from ...core.errors import NotFoundError, SignSpaceError
from ...schemas.user import HistoryCreate, HistoryItem, SettingsResponse, SettingsUpdate
from ...services.auth import require_user_id
from ...services.database import HistoryEntry, User, UserSettings, get_db

router = APIRouter(prefix="/me", tags=["users"])


def _ensure_user(db, uid: str) -> None:
    if db.get(User, uid) is None:
        db.add(User(id=uid))
        db.flush()
    if db.get(UserSettings, uid) is None:
        db.add(UserSettings(user_id=uid))
        db.flush()


@router.get("/settings", response_model=SettingsResponse)
def get_settings(uid: str = Depends(require_user_id), db=Depends(get_db)) -> SettingsResponse:
    _ensure_user(db, uid)
    row = db.get(UserSettings, uid)
    return SettingsResponse(
        tts_enabled=bool(row.tts_enabled),
        tts_voice=row.tts_voice or "en-US",
        save_history=bool(row.save_history),
        show_confidence=bool(row.show_confidence),
    )


@router.put("/settings", response_model=SettingsResponse)
def update_settings(
    payload: SettingsUpdate,
    uid: str = Depends(require_user_id),
    db=Depends(get_db),
) -> SettingsResponse:
    _ensure_user(db, uid)
    row = db.get(UserSettings, uid)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(row, field, value)
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    return SettingsResponse(
        tts_enabled=bool(row.tts_enabled),
        tts_voice=row.tts_voice or "en-US",
        save_history=bool(row.save_history),
        show_confidence=bool(row.show_confidence),
    )


@router.post(
    "/history",
    response_model=HistoryItem,
    status_code=status.HTTP_201_CREATED,
)
def create_history(
    payload: HistoryCreate,
    uid: str = Depends(require_user_id),
    db=Depends(get_db),
) -> HistoryItem:
    """Persist one text-only translation, only with explicit user consent."""
    preferences = db.get(UserSettings, uid)
    if preferences is None or not preferences.save_history:
        raise SignSpaceError(
            "history_consent_required",
            "Translation history is disabled. Enable save_history in settings first.",
            status_code=403,
        )
    entry = HistoryEntry(
        id=str(uuid4()),
        user_id=uid,
        session_id=payload.session_id,
        text=payload.text,
        language=payload.language,
        confidence=payload.confidence,
    )
    db.add(entry)
    db.commit()
    return HistoryItem(
        id=entry.id,
        text=entry.text,
        language=entry.language,  # type: ignore[arg-type]
        confidence=entry.confidence,
        created_at=entry.created_at,
        session_id=entry.session_id,
    )


@router.get("/history", response_model=list[HistoryItem])
def get_history(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    uid: str = Depends(require_user_id),
    db=Depends(get_db),
) -> list[HistoryItem]:
    rows = (
        db.query(HistoryEntry)
        .filter(HistoryEntry.user_id == uid)
        .order_by(HistoryEntry.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [
        HistoryItem(
            id=row.id,
            text=row.text,
            language=row.language,  # type: ignore[arg-type]
            confidence=row.confidence,
            created_at=row.created_at,
            session_id=row.session_id,
        )
        for row in rows
    ]


@router.delete("/history/{history_id}", status_code=204)
def delete_history(
    history_id: str,
    uid: str = Depends(require_user_id),
    db=Depends(get_db),
) -> Response:
    row = (
        db.query(HistoryEntry)
        .filter(HistoryEntry.id == history_id, HistoryEntry.user_id == uid)
        .first()
    )
    if row is None:
        raise NotFoundError("History entry not found")
    db.delete(row)
    db.commit()
    return Response(status_code=204)
