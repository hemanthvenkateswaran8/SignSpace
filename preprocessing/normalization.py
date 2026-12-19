"""Landmark normalisation shared by training and inference.

Inference currently uses MediaPipe's normalised coordinates directly. These
helpers are for offline dataset preparation and must be applied identically
on both sides if enabled.
"""

from __future__ import annotations

from typing import Iterable, Sequence

Point = Sequence[float]


def normalize_landmarks(
    frame: Sequence[Point],
    origin_index: int = 0,
    scale_index: int = 9,
) -> list[tuple[float, float, float]]:
    """Translate by a reference point and scale by a reference distance.

    Returns the input unchanged when the reference distance is too small.
    """
    scale_index = min(scale_index, len(frame) - 1)
    if len(frame) <= max(origin_index, scale_index):
        return [(float(p[0]), float(p[1]), float(p[2])) for p in frame]
    origin = frame[origin_index]
    reference = frame[scale_index]
    scale = ((reference[0] - origin[0]) ** 2 + (reference[1] - origin[1]) ** 2) ** 0.5
    if scale < 1e-6:
        return [(float(p[0]), float(p[1]), float(p[2])) for p in frame]
    return [
        ((float(p[0]) - origin[0]) / scale, (float(p[1]) - origin[1]) / scale, float(p[2]))
        for p in frame
    ]


def flatten_hand_frames(frames: Iterable[Sequence[Point]]) -> list[list[float]]:
    return [
        [float(value) for point in frame for value in point[:3]]
        for frame in frames
    ]
