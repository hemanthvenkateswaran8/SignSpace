# AI model assets

**No pretrained checkpoints, datasets or translator models are bundled.** The
backend reports every model as `unavailable` until a real checkpoint passes the
compatibility smoke test. It will not produce demo or guessed translations.

## Layout

```
ASL/            word recogniser (I3D / TGCN candidates, WLASL research)
ISL/            word recogniser (Swin3D-S / signBridge reference)
Unified/        language identification + sentence translation + MediaPipe assets
model_registry.json  single source of truth for the backend loader
validate_checkpoint.py  compatibility smoke test
```

## Required model contracts

See `documentation/MODEL_INTEGRATION.md`. In short:

* recognisers and language ID: TorchScript modules accepting
  `[1, T, 462]` landmark features and returning `[1, C]` logits, with an
  ordered `labels.json`.
* translator: Python class with `translate(tokens, language) -> str`.

## Licensing checklist

Before adding any checkpoint or dataset, record: source URL, licence, allowed
use, version/commit, checksum, and citation in `documentation/DATA_SOURCES.md`.
Do not integrate a checkpoint whose licence you cannot verify.
