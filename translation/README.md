# Translation research utilities

* `segmentation.py` — groups recognised tokens into phrases using pauses.
* `grammar.py` — deterministic gloss helper for experiments; not a translator.
* `evaluator.py` — BLEU (sacrebleu) and WER/CER (jiwer) with clear errors when
  the metric packages are absent.

Production sentence translation is provided only by a verified adapter listed
in `ai_models/model_registry.json`. Evaluate ASL and ISL separately; never
report a combined score as if the languages were equivalent.
