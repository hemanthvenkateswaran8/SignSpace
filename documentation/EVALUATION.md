# Evaluation plan

Evaluate ASL and ISL separately with disjoint train/validation/test splits.
Never pool scores and present them as one language result.

## Metrics

| Layer | Metric | Tool |
|---|---|---|
| Word recognition | top-1/top-5 accuracy, per-class recall | held-out test set |
| Language identification | accuracy, abstention rate, calibration | validation set |
| Boundaries | segmentation F1 / IoU vs annotations | annotated sequences |
| Sentence translation | BLEU (`sacrebleu`), WER (`jiwer`), human review | held-out sentences |
| Latency | p50/p95 end-to-end frame-to-text | instrumented WebSocket |
| Robustness | lighting, camera angles, occlusion | recorded test protocol |

Run:

```bash
python -m pytest -q
python -c "from translation.evaluator import evaluate_translations; \
print(evaluate_translations(['hello'], ['hello'], ['bleu']))"
```

The evaluator raises an error rather than estimating a metric when its package
is missing. No result is reported until a real model has been evaluated.

## Acceptance before production

1. Every deployed model passes the compatibility smoke test.
2. Accuracy metrics are recorded in the model validation record.
3. Language ID abstains below the configured threshold.
4. No translation event is emitted when any required model is unavailable.
5. Website and mobile both pass camera-permission and reconnect tests.
