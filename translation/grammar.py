"""Language-specific grammar research helpers.

This is a deterministic baseline for experiments, NOT a production translator.
It must be evaluated against held-out sentence-level references before any
quality claim is made. The runtime uses a verified seq2seq translator adapter.
"""

from __future__ import annotations

_LANGUAGE_ORDER = {
    "ASL": ("topic", "comment"),
    "ISL": ("topic", "comment"),
}


def gloss_to_english_skeleton(tokens: list[str], language: str) -> str:
    """Join a token sequence into a readable gloss string (not a translation)."""
    if language.upper() not in _LANGUAGE_ORDER:
        raise ValueError("language must be ASL or ISL")
    words = [token.strip().upper() for token in tokens if token.strip()]
    return " ".join(words)
