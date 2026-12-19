# Preprocessing

Offline utilities for turning licensed datasets into landmark features:

* `normalization.py` — landmark translation/scale helpers.
* `windowing.py` — sliding windows and pause-based boundary detection.

The live backend uses `backend/app/processing/` for frame decoding and
`backend/app/processing/buffer.py` for the same boundary logic. Keep both in
sync when changing the feature contract (462 values).

No video is written by the application. These tools operate only on datasets
you lawfully obtained.
