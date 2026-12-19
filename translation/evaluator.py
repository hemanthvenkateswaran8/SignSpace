"""Sentence-level translation evaluation.

Metrics are only returned when their implementation packages are installed.
No metric is estimated or fabricated.
"""

from __future__ import annotations

from collections.abc import Sequence


def evaluate_translations(
    references: Sequence[str],
    hypotheses: Sequence[str],
    metrics: Sequence[str] = ("bleu",),
) -> dict[str, float]:
    if len(references) != len(hypotheses):
        raise ValueError("references and hypotheses must have equal length")
    if not references:
        raise ValueError("No evaluation examples supplied")
    results: dict[str, float] = {}

    for metric in metrics:
        name = metric.lower()
        if name == "bleu":
            try:
                import sacrebleu  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError("Install sacrebleu to compute BLEU") from exc
            results["bleu"] = float(
                sacrebleu.corpus_bleu(list(hypotheses), [list(references)]).score
            )
        elif name in ("wer", "cer"):
            try:
                import jiwer  # type: ignore[import-not-found]
            except ImportError as exc:
                raise RuntimeError("Install jiwer to compute WER/CER") from exc
            results[name] = float(
                getattr(jiwer, name)(list(references), list(hypotheses))
            )
        else:
            raise ValueError(f"Unsupported metric: {metric}")
    return results
