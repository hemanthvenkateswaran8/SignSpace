# SignSpace Website

**Breaking Communication Barriers**

A Next.js (App Router) client for the SignSpace translation backend. This
project follows the v1 contract in `documentation/API_CONTRACT.md`. It contains
no built-in sign recognition: every translation shown in the UI is text that was
actually received from the configured backend over the WebSocket.

## Setup

```bash
cp .env.example .env.local
npm install
npm run dev
```

Open <http://localhost:3000>.

### Environment

| Variable | Default | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base REST URL for `/api/v1` |
| `NEXT_PUBLIC_WS_URL` | derived from API URL | WebSocket base URL for `/ws/v1/translate` |
| `NEXT_PUBLIC_FIREBASE_*` | unset | Optional Firebase web config for sign-in/registration |

If `NEXT_PUBLIC_WS_URL` is omitted, the client derives it from
`NEXT_PUBLIC_API_URL` (`http` → `ws`, `https` → `wss`). Use a secure origin
(HTTPS or `localhost`) for camera access.

## Scripts

```bash
npm run dev        # local development server
npm run build      # production build
npm run start      # serve a production build
npm run typecheck  # tsc --noEmit
```

## How the client works

1. Requests camera permission only when **Start camera** is pressed.
2. Creates a session with `POST /api/v1/sessions` using `language_mode: "auto"`.
3. Connects to `/ws/v1/translate?session_id=...` and sends a `config` message
   (`fps`, `jpeg_quality`, `tts_enabled`).
4. Captures the mirrored preview's underlying video into a detached canvas and
   sends JPEG frames as base64 at 10 fps / quality 70 by default. Frames are
   skipped while paused or disconnected. FPS is adjustable in Controls.
5. Sends `control` messages (pause/resume/reset/stop) and `ping` keepalives.
   Server `pong`, `status`, `translation`, `notice`, and `error` messages are
   handled. Transient disconnects reconnect with exponential backoff.
6. Displays translations only when the server sends a `translation` event. If
   the server reports `model_unavailable`, the banner reads **"Recognition
   models are not loaded on the server yet"**, frame capture stops, and no demo
   text is shown.

The preview is mirrored for a natural selfie view, but frames are captured from
the raw video element and sent **unmirrored**. Video is processed in memory and
is never stored or uploaded as video.

## TTS and history

- **TTS** uses the browser's `window.speechSynthesis` only; there is no backend
  TTS dependency. Unsupported browsers keep the toggle disabled.
- **History** is session-only. It is kept in React state for the current tab,
  requires an explicit consent checkbox, stores text only (never video), and
  is never sent to the server. An empty history is shown as empty — entries are
  added only for real final translations returned by the backend.

## Authentication

When the `NEXT_PUBLIC_FIREBASE_*` variables are set, a compact account panel
offers email/password sign-in and registration through Firebase Authentication.
`getIdToken()` returns a real ID token for the authenticated REST helpers
(`getSettings`, `putSettings`, `getHistory`) in `lib/api.ts`. Without Firebase
config the panel states that sign-in is unavailable; it never creates a fake
account or token. Live translation does not require an account.
