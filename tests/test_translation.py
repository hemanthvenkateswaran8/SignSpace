"""Translation research utility tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from translation.evaluator import evaluate_translations
from translation.grammar import gloss_to_english_skeleton
from translation.segmentation import TimedToken, segment_tokens


def test_segment_tokens_on_pause():
    tokens = [
        TimedToken("HELLO", 0, 400),
        TimedToken("WORLD", 450, 900),
        TimedToken("AGAIN", 2000, 2400),
    ]
    segments = segment_tokens(tokens, pause_ms=500)
    assert [segment.tokens for segment in segments] == [
        ["HELLO", "WORLD"],
        ["AGAIN"],
    ]


def test_gloss_helper_is_not_a_translation():
    assert gloss_to_english_skeleton(["hello", "world"], "ASL") == "HELLO WORLD"


def test_evaluator_requires_metric_packages():
    with pytest.raises(RuntimeError, match="sacrebleu"):
        evaluate_translations(["hello"], ["hello"], ["bleu"])


def test_evaluator_rejects_mismatched_lengths():
    with pytest.raises(ValueError, match="equal length"):
        evaluate_translations(["a", "b"], ["a"], ["bleu"])
