# Model integration contract

## Rule

No checkpoint is loaded unless `ai_models/validate_checkpoint.py` produced a
validation record with `smoke_test_passed: true`. Passing the smoke test proves
compatibility only — not accuracy. Record accuracy separately in the model's
validation JSON with `accuracy_evaluated: true` and real metrics.

## Landmark feature contract

`backend/app/processing/landmarks.py` emits exactly **462** floats per frame:

| Source | Values |
|---|---|
| 2 hands x 21 points x (x, y, z) | 126 |
| Pose 33 points x (x, y, visibility) | 132 |
| Face 68 evenly sampled points x (x, y, z) | 204 |

Missing hands/face are zero-filled. Coordinates are MediaPipe-normalised.
Every model in the registry must declare `feature_dim: 462`.

## TorchScript models (language ID, ASL, ISL)

```python
# Export
torch.jit.save(torch.jit.script(model), "ai_models/ASL/checkpoints/asl_i3d.pt")
```

Required callable interface:

```text
forward(features: Tensor[1, T, 462]) -> Tensor[1, C]
```

`C` must equal the number of strings in `labels.json`:
`{"labels": ["HELLO", "THANK_YOU", ...]}` in class-index order.
For language ID, labels are exactly `["ASL", "ISL"]`.

The window size `T` should be 90 (see `WINDOW_SIZE`); variable-length models
must accept the same shape during the smoke test.

## Python translator

Registry entry:

```json
{
  "kind": "python",
  "module": "ai_models/Unified/translator_adapter.py",
  "class_name": "Translator",
  "validation": "ai_models/Unified/translator_validation.json"
}
```

Implement:

```python
class Translator:
    def translate(self, tokens: list[str], language: str) -> str: ...
```

The translator must be a real verified seq2seq model or equivalent validated
system. A gloss joiner is **not** a sentence translation model. The template
`translator_adapter.example.py` raises `NotImplementedError` on purpose.

## Validation

```bash
python ai_models/validate_checkpoint.py --entry-id asl_recognizer_v1
python ai_models/validate_checkpoint.py --entry-id isl_recognizer_v1
python ai_models/validate_checkpoint.py --entry-id language_id_temporal_v1
python ai_models/validate_checkpoint.py --entry-id english_translator_v1
```

On failure the script writes a validation record with the reason and exits
non-zero. The backend will continue to report `unavailable`.

## Research references (verify before use)

* ASL: WLASL (word level), How2Sign (continuous), I3D, TGCN.
* ISL: signBridge / Swin3D-S, licensed ISL corpora.
* Language identification must use multi-sign temporal evidence and abstain
  on low confidence; a single gesture is not sufficient.
