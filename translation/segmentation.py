"""Sign-boundary detection from recognised token timelines."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class TimedToken:
    label: str
    start_ms: int
    end_ms: int
    confidence: float = 1.0


@dataclass(slots=True)
class TokenSegment:
    tokens: list[str]
    start_ms: int
    end_ms: int
    confidence: float


def segment_tokens(
    tokens: list[TimedToken], pause_ms: int = 400, max_duration_ms: int = 6000
) -> list[TokenSegment]:
    """Group consecutive tokens into phrases separated by pauses."""
    if not tokens:
        return []
    tokens = sorted(tokens, key=lambda token: token.start_ms)
    segments: list[TokenSegment] = []
    group: list[TimedToken] = [tokens[0]]
    for token in tokens[1:]:
        gap = token.start_ms - group[-1].end_ms
        too_long = token.end_ms - group[0].start_ms > max_duration_ms
        if gap > pause_ms or too_long:
            segments.append(_make_segment(group))
            group = [token]
        else:
            group.append(token)
    segments.append(_make_segment(group))
    return segments


def _make_segment(group: list[TimedToken]) -> TokenSegment:
    return TokenSegment(
        tokens=[token.label for token in group],
        start_ms=group[0].start_ms,
        end_ms=group[-1].end_ms,
        confidence=min(token.confidence for token in group),
    )
