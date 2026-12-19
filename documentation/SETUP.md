# Setup

## Prerequisites

* Python 3.12 (deployment target)
* Node.js 20+ and npm
* Flutter SDK 3.4+ (for mobile; not installed in the current build environment)
* Firebase project for authentication (optional for REST/WS development)

## Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
. .venv/Scripts/activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Endpoints:

* Docs: `http://localhost:8000/docs`
* Health: `http://localhost:8000/api/v1/health`
* Models: `http://localhost:8000/api/v1/models`

To enable camera processing, download the MediaPipe `.task` files described
in `ai_models/Unified/README.md` into `ai_models/Unified/mediapipe/`.

To enable recognition, add licensed checkpoints and run the validation script
for each registry entry. Until then the API honestly reports unavailable.

## Website

```bash
cd frontend/website
npm install
cp .env.example .env.local
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000` and
`NEXT_PUBLIC_WS_URL=ws://localhost:8000` in `.env.local`.

## Mobile

```bash
cd frontend/mobile
flutter pub get
flutter run --dart-define=SIGNSPACE_API_BASE_URL=http://<host-ip>:8000 \
            --dart-define=SIGNSPACE_WS_BASE_URL=ws://<host-ip>:8000
```

Use a reachable host IP (not `localhost`) when running on a physical device.
Add camera permissions to the generated Android/iOS platform projects.

## Firebase

Set `FIREBASE_PROJECT_ID` and either `FIREBASE_CREDENTIALS_PATH` or
`GOOGLE_APPLICATION_CREDENTIALS` for a service account. Web and mobile clients
must use the same Firebase project. Without it, protected endpoints return
503; no user is simulated.
