"""Optional server-side text-to-speech.

Clients use native on-device speech synthesis by default. This endpoint is a
capability only: it returns None (HTTP 503) when no engine is installed.
"""

from __future__ import annotations

import tempfile
from pathlib import Path


def synthesize(text: str, voice: str | None = None) -> bytes | None:
    if not text.strip() or len(text) > 1000:
        return None
    try:
        import pyttsx3  # type: ignore[import-not-found]
    except ImportError:
        return None
    try:
        engine = pyttsx3.init()
        if voice:
            for candidate in engine.getProperty("voices"):
                if voice.lower() in str(candidate.id).lower():
                    engine.setProperty("voice", candidate.id)
                    break
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "speech.wav"
            engine.save_to_file(text, str(output))
            engine.runAndWait()
            if not output.is_file():
                return None
            return output.read_bytes()
    except Exception:
        return None
