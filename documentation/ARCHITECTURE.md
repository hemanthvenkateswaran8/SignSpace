# Architecture

## Components

| Component | Responsibility |
|---|---|
| `frontend/website` | Browser camera, frame capture, WebSocket client, accessible UI, native TTS |
| `frontend/mobile` | Flutter camera, REST/WebSocket client, native TTS |
| `backend/app/api` | Health, model info, sessions, settings, history, TTS capability |
| `backend/app/websocket` | Real-time frame/control stream |
| `backend/app/processing` | JPEG decode, MediaPipe landmarks, sliding window, boundaries |
| `backend/app/ml` | Verified model loading, language ID, recognition, translation |
| `backend/app/services` | Auth, database, session lifecycle, translation pipeline |
| `ai_models` | Checkpoint registry and compatibility validation |

## Runtime flow

1. Client creates a session via `POST /api/v1/sessions` (`language_mode: auto`).
2. Client opens `/ws/v1/translate?session_id=...`.
3. Client sends JPEG frames (base64) at a suggested 8–10 fps. The server
   enforces `MAX_FRAMES_PER_SECOND` and `MAX_FRAME_BYTES`.
4. `FrameProcessor` extracts hand, pose and face landmarks. Missing runtime
   dependencies produce `processing_unavailable`, not placeholder landmarks.
5. `LandmarkWindow` accumulates a temporal window (462 features/frame) and
   detects sign boundaries from motion energy.
6. `LanguageIdentifier` requires at least `MIN_LANGUAGE_FRAMES` and confidence
   above `LANGUAGE_CONFIDENCE_THRESHOLD`; otherwise it returns
   `insufficient_input`.
7. The router selects the matching recogniser. Recognised tokens are passed to
   the sentence translator.
8. The server emits a `translation` event with language, confidence and
   `is_final`; the buffer resets at a boundary.

## Failure behaviour

| Condition | Server response |
|---|---|
| No MediaPipe assets/deps | `error: processing_unavailable` |
| No verified language ID | `error: model_unavailable` |
| Short/uncertain input | `notice: insufficient_input` |
| Missing recogniser/translator | `error: model_unavailable` |
| Too many frames | `error: rate_limited` |
| Firebase not configured | REST 503 / WS close 4401 |

The system never returns guessed text, never defaults to ASL, and never
performs manual language selection in `auto` mode.

## Deployment notes

* Use one backend process for in-memory sessions, or add a shared session
  store (Redis) when scaling horizontally.
* Terminate TLS in front of FastAPI; use `wss://` in production.
* Use PostgreSQL via `DATABASE_URL=postgresql+psycopg://...`.
* Use a GPU-backed host for inference when the models require it.
