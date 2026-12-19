"""Sliding landmark window with motion-based sign boundary detection."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from .landmarks import FEATURE_DIM, LandmarkFrame


@dataclass(slots=True)
class LandmarkWindow:
    max_frames: int = 90
    quiet_frames: int = 0
    frames: deque[LandmarkFrame] = field(default_factory=deque)

    def append(self, frame: LandmarkFrame) -> None:
        energy = self._motion_energy(frame)
        self.frames.append(frame)
        # A hand moving less than this threshold is treated as a rest pose.
        if energy < 0.012:
            self.quiet_frames += 1
        else:
            self.quiet_frames = 0
        while len(self.frames) > self.max_frames:
            self.frames.popleft()

    def _motion_energy(self, frame: LandmarkFrame) -> float:
        if not self.frames:
            return 1.0
        previous = self.frames[-1]
        pairs = 0
        total = 0.0
        for hand_index in range(min(len(frame.hands), len(previous.hands))):
            current_hand = frame.hands[hand_index]
            previous_hand = previous.hands[hand_index]
            for a, b in zip(current_hand, previous_hand):
                total += math.dist(a[:2], b[:2])
                pairs += 1
        if pairs == 0:
            for a, b in zip(frame.pose[:17], previous.pose[:17]):
                total += math.dist(a[:2], b[:2])
                pairs += 1
        return total / pairs if pairs else 0.0

    @property
    def size(self) -> int:
        return len(self.frames)

    @property
    def is_full(self) -> bool:
        return len(self.frames) >= self.max_frames

    def at_boundary(self, quiet_threshold: int = 6) -> bool:
        return self.quiet_frames >= quiet_threshold and self.size >= 8

    def features(self) -> list[list[float]]:
        return [frame.features() for frame in self.frames]

    def clear(self) -> None:
        self.frames.clear()
        self.quiet_frames = 0

    @staticmethod
    def expected_dim() -> int:
        return FEATURE_DIM
