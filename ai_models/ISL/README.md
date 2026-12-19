# ISL models

No checkpoint or dataset is bundled. Do not assume recognition works.

## Candidate references

| Item | Notes | Status |
|---|---|---|
| signBridge | Swin3D-S based ISL recognition reference implementation | Reference only |
| ISL datasets | Availability and licence must be checked per dataset | Not downloaded |

## Integration requirements

Same as ASL: TorchScript checkpoint in `checkpoints/`, ordered labels in
`labels/isl.json`, then run:

```bash
python ai_models/validate_checkpoint.py --entry-id isl_recognizer_v1
```

Verify the upstream checkpoint licence and report accuracy on a held-out ISL
test set; ASL metrics must not be reused for ISL.
