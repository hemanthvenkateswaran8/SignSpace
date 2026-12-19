# Unified models (language ID + sentence translation)

No checkpoint or translator implementation is bundled.

- `language_id.pt` — TorchScript classifier over the 462-value landmark
  feature window with labels `["ASL", "ISL"]` in `labels/language_id.json`.
- `translator_adapter.py` — your implementation of
  `Translator.translate(tokens: list[str], language: str) -> str`, based on a
  verified sequence-to-sequence model. Use `translator_adapter.example.py` as
  the interface template; it deliberately raises `NotImplementedError` and is
  never loaded by the registry.

Language identification must be trained on validated multi-sign sequences,
not a single hand gesture, and must abstain when confidence is below the
configured threshold.

## MediaPipe assets

`mediapipe/` must contain the `.task` model bundles:

```bash
curl -L -o mediapipe/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
curl -L -o mediapipe/pose_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task
curl -L -o mediapipe/face_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
```

Verify checksums and licences before production use.
