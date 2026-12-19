"""OpenCV + MediaPipe frame decoding and landmark extraction.

Heavy dependencies are optional at import time so the API can still start and
report an honest `unavailable` status when they are missing.
"""

from __future__ import annotations

import base64
import binascii
from pathlib import Path
from typing import Any

from ..core.config import Settings, get_settings
from ..core.errors import (
    InvalidFrameError,
    ProcessingUnavailableError,
)
from ..core.logging import get_logger
from .landmarks import LandmarkFrame

logger = get_logger(__name__)


class FrameProcessor:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._cv2: Any = None
        self._mp: Any = None
        self._hands: Any = None
        self._pose: Any = None
        self._face: Any = None

    def _required_models(self) -> dict[str, Path]:
        directory = self.settings.mediapipe_assets_dir
        return {
            "hand": directory / "hand_landmarker.task",
            "pose": directory / "pose_landmarker.task",
            "face": directory / "face_landmarker.task",
        }

    def availability(self) -> tuple[bool, str | None]:
        try:
            import cv2  # type: ignore[import-not-found]
            import mediapipe as mp  # type: ignore[import-not-found]
        except ImportError:
            return False, "opencv-python and mediapipe are not installed"
        missing = [name for name, path in self._required_models().items() if not path.is_file()]
        if missing:
            return False, "missing MediaPipe model assets: " + ", ".join(missing)
        return True, None

    def _ensure_loaded(self) -> None:
        if self._hands is not None:
            return
        available, reason = self.availability()
        if not available:
            raise ProcessingUnavailableError(reason or "Video processing unavailable")
        try:
            import cv2  # type: ignore[import-not-found]
            import mediapipe as mp  # type: ignore[import-not-found]
            from mediapipe.tasks.python import vision  # type: ignore[import-not-found]

            self._cv2 = cv2
            self._mp = mp
            models = self._required_models()
            self._hands = vision.HandLandmarker.create_from_options(
                vision.HandLandmarkerOptions(
                    base_options=vision.BaseOptions(model_asset_path=str(models["hand"])),
                    num_hands=2,
                    running_mode=vision.RunningMode.VIDEO,
                )
            )
            self._pose = vision.PoseLandmarker.create_from_options(
                vision.PoseLandmarkerOptions(
                    base_options=vision.BaseOptions(model_asset_path=str(models["pose"])),
                    running_mode=vision.RunningMode.VIDEO,
                )
            )
            self._face = vision.FaceLandmarker.create_from_options(
                vision.FaceLandmarkerOptions(
                    base_options=vision.BaseOptions(model_asset_path=str(models["face"])),
                    running_mode=vision.RunningMode.VIDEO,
                    num_faces=1,
                )
            )
        except Exception as exc:
            logger.error("MediaPipe initialisation failed: %s", type(exc).__name__)
            raise ProcessingUnavailableError("MediaPipe could not be initialised") from exc

    def decode_jpeg(self, encoded: str) -> Any:
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise InvalidFrameError("Frame data is not valid base64") from exc
        if not raw:
            raise InvalidFrameError("Empty frame data")
        if len(raw) > self.settings.max_frame_bytes:
            raise InvalidFrameError("Frame exceeds maximum allowed size")
        if self._cv2 is None:
            available, reason = self.availability()
            if not available:
                raise ProcessingUnavailableError(reason or "Video processing unavailable")
            import cv2  # type: ignore[import-not-found]

            self._cv2 = cv2
        try:
            import numpy as np  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ProcessingUnavailableError("numpy is not installed") from exc
        buffer = np.frombuffer(raw, dtype=np.uint8)
        frame = self._cv2.imdecode(buffer, self._cv2.IMREAD_COLOR)
        if frame is None:
            raise InvalidFrameError("Frame is not a valid JPEG image")
        return frame

    def extract(self, encoded: str, sequence: int, timestamp_ms: int | None = None) -> LandmarkFrame:
        self._ensure_loaded()
        bgr = self.decode_jpeg(encoded)
        rgb = self._cv2.cvtColor(bgr, self._cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        ts = int(timestamp_ms if timestamp_ms is not None else sequence)

        hands_result = self._hands.detect_for_video(image, ts)
        pose_result = self._pose.detect_for_video(image, ts)
        face_result = self._face.detect_for_video(image, ts)

        hands = [
            [(float(p.x), float(p.y), float(p.z)) for p in hand]
            for hand in (hands_result.hand_landmarks or [])
        ][:2]
        pose = [
            (float(p.x), float(p.y), float(p.z), float(p.visibility))
            for p in (pose_result.pose_landmarks or [])
        ][:33]
        face = [
            [(float(p.x), float(p.y), float(p.z)) for p in landmark]
            for landmark in (face_result.face_landmarks or [])
        ][:1]
        return LandmarkFrame(
            sequence=sequence,
            timestamp_ms=ts,
            hands=hands,
            pose=pose,
            face=face[0] if face else [],
        )
