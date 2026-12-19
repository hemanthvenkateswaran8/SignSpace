"""Offline preprocessing utility tests."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from preprocessing.normalization import normalize_landmarks
from preprocessing.windowing import Segment, sliding_windows, split_on_pauses


def test_normalize_landmarks_translates_and_scales():
    frame = [(0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (4.0, 0.0, 0.0)]
    result = normalize_landmarks(frame, scale_index=1)
    assert result[0] == (0.0, 0.0, 0.0)
    assert result[1] == (1.0, 0.0, 0.0)
    assert result[2] == (2.0, 0.0, 0.0)


def test_normalize_landmarks_handles_degenerate_scale():
    frame = [(1.0, 1.0, 0.0), (1.0, 1.0, 0.0)]
    assert normalize_landmarks(frame) == [(1.0, 1.0, 0.0), (1.0, 1.0, 0.0)]


def test_sliding_windows():
    frames = list(range(10))
    windows = sliding_windows(frames, window_size=4, stride=2)
    assert windows == [[0, 1, 2, 3], [2, 3, 4, 5], [4, 5, 6, 7], [6, 7, 8, 9]]


def test_split_on_pauses():
    energies = [0.5, 0.4, 0.5, 0.001, 0.001, 0.001, 0.001, 0.5]
    segments = split_on_pauses(energies, threshold=0.01, min_quiet=3)
    assert isinstance(segments[0], Segment)
    assert segments[0].start == 0
    assert segments[-1].end == len(energies)
