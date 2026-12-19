# SignSpace backend

FastAPI service shared by the website and mobile application.

## Run

```bash
python -m venv .venv
. .venv/Scripts/activate    # Windows
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Service status (honest availability flags) |
| GET | `/api/v1/models` | Registry status and checkpoint metadata |
| POST | `/api/v1/sessions` | Create translation session (`auto`) |
| GET/DELETE | `/api/v1/sessions/{id}` | Inspect / end session |
| GET/PUT | `/api/v1/me/settings` | Firebase-authenticated preferences |
| GET/DELETE | `/api/v1/me/history` | Text-only history |
| POST | `/api/v1/tts` | 503 unless an engine is installed |
| WS | `/ws/v1/translate` | Real-time frames and translation events |

See `../documentation/API_CONTRACT.md` for exact message shapes.

## Optional dependencies

The API starts without PyTorch, OpenCV, MediaPipe or Firebase. Missing
components are reported as `unavailable` instead of being simulated. Install
`requirements.txt` and the MediaPipe `.task` assets in
`../ai_models/Unified/mediapipe/` to enable processing.

## Tests

```bash
pytest -q
```

Tests cover REST endpoints, WebSocket protocol, auto-routing control flow with
explicit in-test fakes, and the abstention behaviour. They never assert that a
real checkpoint produces text.
