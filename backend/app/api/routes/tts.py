"""Optional server-side speech synthesis endpoint."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from ...services.tts import synthesize

router = APIRouter(tags=["tts"])


class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    voice: str | None = Field(default=None, max_length=100)


@router.post("/tts")
def text_to_speech(payload: TTSRequest) -> Response:
    audio = synthesize(payload.text, payload.voice)
    if audio is None:
        raise HTTPException(
            status_code=503,
            detail="Server-side TTS is not available; use native device speech synthesis",
        )
    return Response(content=audio, media_type="audio/wav")
