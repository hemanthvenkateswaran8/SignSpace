"""Landmark data structures and feature encoding.

Feature layout (fixed length, 462 values):
  * two hands x 21 landmarks x (x, y, z) = 126
  * pose x 33 landmarks x (x, y, z, visibility) = 132
  * face x 68 evenly sampled landmarks x (x, y, z) = 204
Coordinates are normalised by MediaPipe. Missing landmarks are encoded as zeros.
"""

from __future__ import annotations

from dataclasses import dataclass, field

HAND_COUNT = 2
HAND_POINTS = 21
POSE_POINTS = 33
POSE_VALUES = 4
FACE_POINTS = 68
FEATURE_DIM = HAND_COUNT * HAND_POINTS * 3 + POSE_POINTS * POSE_VALUES + FACE_POINTS * 3

Point = tuple[float, float, float]


@dataclass(slots=True)
class LandmarkFrame:
    sequence: int
    timestamp_ms: int
    hands: list[list[Point]] = field(default_factory=list)
    pose: list[Point] = field(default_factory=list)
    face: list[Point] = field(default_factory=list)

    def features(self) -> list[float]:
        out: list[float] = []

        for hand_index in range(HAND_COUNT):
            hand = self.hands[hand_index] if hand_index < len(self.hands) else []
            for point_index in range(HAND_POINTS):
                if point_index < len(hand):
                    out.extend(float(v) for v in hand[point_index][:3])
                else:
                    out.extend((0.0, 0.0, 0.0))

        for point_index in range(POSE_POINTS):
            if point_index < len(self.pose):
                values = self.pose[point_index][:POSE_VALUES]
                out.extend(float(v) for v in values)
                out.extend([0.0] * (POSE_VALUES - len(values)))
            else:
                out.extend([0.0] * POSE_VALUES)

        sampled: list[Point] = []
        if self.face:
            step = len(self.face) / FACE_POINTS
            sampled = [self.face[min(len(self.face) - 1, int(i * step))] for i in range(FACE_POINTS)]
        for point in sampled:
            out.extend(float(v) for v in point[:3])
        if len(sampled) < FACE_POINTS:
            out.extend([0.0] * ((FACE_POINTS - len(sampled)) * 3))

        if len(out) != FEATURE_DIM:  # pragma: no cover - guards encoding regressions
            raise RuntimeError(f"Feature encoding produced {len(out)} values, expected {FEATURE_DIM}")
        return out
