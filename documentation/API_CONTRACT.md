# SignSpace API Contract (v1)

This document is the single source of truth for communication between the
Next.js website, the Flutter mobile application, and the FastAPI backend.

Both clients MUST connect to the same backend deployment.

## Configuration

| Variable | Used by | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | website | Base REST URL, e.g. `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL` | website | WebSocket base URL, e.g. `ws://localhost:8000` |
| `SIGSPACE_API_BASE_URL` | mobile | Base REST URL |
| `SIGSPACE_WS_BASE_URL` | mobile | WebSocket base URL |
| `NEXT_PUBLIC_FIREBASE_*` | website | Firebase web config for sign-in/registration |
| Firebase platform config files | mobile | Firebase Authentication on Android/iOS |

## REST endpoints

### `GET /api/v1/health`

```json
{
  "status": "ok" | "degraded",
  "version": "0.1.0",
  "timestamp": "2026-01-01T00:00:00Z",
  "services": {
    "database": "available" | "unavailable",
    "camera_processing": "available" | "unavailable",
    "asl_model": "available" | "unavailable",
    "isl_model": "available" | "unavailable",
    "language_identifier": "available" | "unavailable",
    "translator": "available" | "unavailable"
  }
}
```

### `GET /api/v1/models`

```json
{
  "language_identification": {
    "status": "available" | "unavailable",
    "architecture": "temporal-cnn",
    "checkpoint": "ai_models/Unified/language_id.pt"
  },
  "recognizers": [
    {
      "language": "ASL",
      "status": "available" | "unavailable",
      "architecture": "i3d",
      "checkpoint": "ai_models/ASL/checkpoints/model.pt",
      "vocabulary_size": 0
    }
  ],
  "translator": {
    "status": "available" | "unavailable",
    "architecture": "seq2seq"
  }
}
```

`unavailable` means no verified checkpoint was loaded. Clients must show this
state clearly and must not invent translations.

### `POST /api/v1/sessions`

Request:

```json
{ "language_mode": "auto", "tts_enabled": false }
```

Only `auto` is supported for normal translation. Explicit `ASL`/`ISL` is
reserved for evaluation and must be enabled by server configuration.

Response:

```json
{
  "session_id": "uuid",
  "language_mode": "auto",
  "status": "active",
  "created_at": "2026-01-01T00:00:00Z",
  "expires_at": "2026-01-01T01:00:00Z"
}
```

### `GET /api/v1/sessions/{session_id}`

Returns the session object above. `404` when missing or expired.

### `DELETE /api/v1/sessions/{session_id}`

`204 No Content`.

### `GET /api/v1/me/settings`, `PUT /api/v1/me/settings`

Requires `Authorization: Bearer <Firebase ID token>`.

```json
{
  "tts_enabled": true,
  "tts_voice": "en-US",
  "save_history": false,
  "show_confidence": true
}
```

### `POST /api/v1/me/history`

Requires authentication **and** `save_history: true` in the user's settings.
Stores text only — never frames, video or landmarks. Returns `403` with
`error: "history_consent_required"` when consent is absent.

```json
{ "text": "hello", "language": "ASL", "confidence": 0.91, "session_id": "uuid" }
```

### `GET /api/v1/me/history?limit=50&offset=0`, `DELETE /api/v1/me/history/{id}`

Requires authentication. Only rows belonging to the authenticated user are
returned. History is only written when `save_history` is explicitly true.

### `POST /api/v1/tts` (optional capability)

```json
{ "text": "hello", "voice": "en-US" }
```

Returns `audio/wav` bytes when a TTS engine is installed, otherwise `503`.
Browser/mobile clients use native on-device speech synthesis by default.

## WebSocket: `/ws/v1/translate`

Query parameters: `session_id` (required), `token` (optional Firebase ID token).

### Client -> server

```json
{ "type": "config", "fps": 10, "jpeg_quality": 70, "tts_enabled": false }
```

```json
{ "type": "frame", "sequence": 12, "timestamp_ms": 1700000000000, "encoding": "jpeg", "data": "<base64 bytes>" }
```

```json
{ "type": "control", "action": "pause" | "resume" | "reset" | "stop" }
```

```json
{ "type": "ping" }
```

### Server -> client

```json
{ "type": "status", "status": "active" | "paused" | "stopped", "session_id": "uuid", "message": "..." }
```

```json
{
  "type": "translation",
  "text": "hello",
  "language": "ASL" | "ISL",
  "confidence": 0.91,
  "is_final": true,
  "session_status": "active",
  "sequence": 12,
  "timestamp": "2026-01-01T00:00:00Z"
}
```

```json
{ "type": "notice", "code": "insufficient_input", "message": "Keep signing so the language can be identified", "retryable": true }
```

```json
{ "type": "error", "code": "model_unavailable" | "processing_unavailable" | "invalid_message", "message": "...", "retryable": false }
```

```json
{ "type": "pong" }
```

### Guarantees

* The backend NEVER returns guessed or demo recognition text. If no verified
  checkpoint is loaded, it emits `{ "type": "error", "code": "model_unavailable" }`
  and no translation event.
* Language is never selected manually during normal translation; the router
  `auto` mode makes the decision from temporal evidence.
* Frames are processed in memory and are not persisted unless a user with
  explicit consent saves a translation history entry (text only, never video).
