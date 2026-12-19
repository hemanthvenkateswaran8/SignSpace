"""Temporal windowing and sign-boundary utilities."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

FrameT = Sequence[Sequence[float]]


def sliding_windows(
    frames: Sequence[FrameT], window_size: int, stride: int = 1
) -> list[list[FrameT]]:
    if window_size <= 0 or stride <= 0:
        raise ValueError("window_size and stride must be positive")
    if len(frames) < window_size:
        return []
    return [
        list(frames[start : start + window_size])
        for start in range(0, len(frames) - window_size + 1, stride)
    ]


@dataclass(slots=True)
class Segment:
    start: int
    end: int
    label: str | None = None
    confidence: float = 1.0


def split_on_pauses(
    motions: Iterable[float], threshold: float = 0.012, min_quiet: int = 6
) -> list[Segment]:
    """Split a motion-energy sequence into segments at sustained pauses."""
    values = list(motions)
    if not values:
        return []
    segments: list[Segment] = []
    start = 0
    quiet = 0
    for index, energy in enumerate(values):
        if energy < threshold:
            quiet += 1
        else:
            quiet = 0
        if quiet >= min_quiet and index - min_quiet + 1 > start:
            end = index - min_quiet + 1
            segments.append(Segment(start=start, end=end))
            start = index + 1
            quiet = 0
    if start < len(values):
        segments.append(Segment(start=start, end=len(values)))
    return segments
