# SignSpace

**Breaking Communication Barriers**

SignSpace is a unified real-time sign-language translation ecosystem that
converts **ASL** and **ISL** signing into English text, with automatic language
identification and no manual language selection during normal use.

> **Current status: integration scaffold, not a trained product.** No
> pretrained checkpoints or datasets are included. The backend reports models
> as `unavailable` and emits explicit errors rather than fabricated
> recognition results. See [documentation/MODEL_INTEGRATION.md](documentation/MODEL_INTEGRATION.md).

## Architecture

```text
Next.js website        Flutter mobile app
        \                    /
         REST + WebSocket (v1)
                  |
              FastAPI
                  |
   OpenCV + MediaPipe landmark extraction
                  |
   Temporal window + sign-boundary detection
                  |
   Automatic ASL / ISL identification (abstains on low confidence)
                  |
      ASL recogniser  /  ISL recogniser
                  |
      English sentence translation engine
                  |
      English text (+ optional speech)
```

Both clients use the same backend contract:
[documentation/API_CONTRACT.md](documentation/API_CONTRACT.md).

## Repository layout

```text
frontend/website/   Next.js + TypeScript + Tailwind
frontend/mobile/    Flutter + Dart
backend/            FastAPI, OpenCV/MediaPipe pipeline, WebSockets, auth, DB
ai_models/          ASL, ISL and Unified model registry + validation tooling
datasets/           Empty, licence-checked workspace (no videos committed)
preprocessing/      Offline dataset normalisation and windowing
translation/        Segmentation, grammar helpers and evaluation metrics
tests/              Offline utility tests
backend/tests/      REST, WebSocket and pipeline tests
documentation/      Architecture, setup, integration, evaluation, privacy
```

## Quick start

### Backend

Python 3.12 is the deployment target.

```bash
cd backend
python -m venv .venv
. .venv/Scripts/activate        # Windows
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

If the heavy packages are not installed, the API still starts and reports
`camera_processing: unavailable` plus `model: unavailable` in
`GET /api/v1/health`. That is intentional and truthful.

Run tests:

```bash
pytest -q
```

### Website

```bash
cd frontend/website
npm install
cp .env.example .env.local
npm run dev
```

### Mobile

```bash
cd frontend/mobile
flutter pub get
flutter run --dart-define=SIGNSPACE_API_BASE_URL=http://<your-ip>:8000 \
            --dart-define=SIGNSPACE_WS_BASE_URL=ws://<your-ip>:8000
```

See [documentation/SETUP.md](documentation/SETUP.md) for full details.

## What works today

* Camera capture, permission/error handling, pause/resume/reset/stop UI.
* Base64 JPEG frame streaming over WebSocket with rate limiting.
* Shared v1 message schema for both clients.
* OpenCV/MediaPipe landmark extraction **when** dependencies and `.task`
  assets are installed.
* Fixed 462-value landmark feature encoder and sliding window with
  motion-based sign-boundary detection.
* Automatic language-identification and model-routing **logic** that abstains
  on short or low-confidence input.
* Verified-checkpoint loader: a model is used only after a compatibility smoke
  test passes.
* Firebase authentication integration, user preferences and text-only
  history (requires Firebase configuration).
* Honest system status, structured errors, optional native TTS.

## What is not included

* No pretrained ASL/ISL recognition models, language ID model or sentence
  translator.
* No sign-language datasets or synthetic recognition output.
* No claim of recognition accuracy. Evaluation is described in
  [documentation/EVALUATION.md](documentation/EVALUATION.md).

## Privacy

Camera frames are processed in memory and never stored. History stores text
only, and only when a user explicitly enables it. See
[documentation/PRIVACY.md](documentation/PRIVACY.md).
