# ASL models

No checkpoint or dataset is bundled. Do not assume recognition works.

## Candidate architectures and datasets

| Item | Notes | Status |
|---|---|---|
| WLASL | Word-level ASL videos; check dataset licence and terms before use | Not downloaded |
| How2Sign | Continuous ASL with sentences; useful for translation research | Not downloaded |
| I3D | Video action recognition baseline used in ASL work | Not integrated |
| TGCN | Graph-based hand trajectory model | Not integrated |

## Integration requirements

1. Obtain a checkpoint you are licensed to use and that matches the input
   contract in `documentation/MODEL_INTEGRATION.md` (462 landmark features).
2. Export it to TorchScript (`torch.jit.save`) and place it in `checkpoints/`.
3. Write ordered class labels to `labels/wlasl.json` as `{"labels": [...]}`.
4. Run `python ai_models/validate_checkpoint.py --entry-id asl_recognizer_v1`.
5. Evaluate accuracy separately on a held-out set before claiming performance.

Only after step 4 passes will `/api/v1/models` report this recogniser as
`available`. Camera frames are never stored in this repository.
