# SignSpace mobile client

Flutter/Dart mobile client for **SignSpace — Breaking Communication Barriers**.

This app streams JPEG frames from the device camera to the SignSpace FastAPI
backend over WebSocket and displays only *verified* translations returned by
the server. It never fabricates recognition results, never selects the sign
language manually in the normal flow (`language_mode: auto`), and never stores
camera frames. Session history is text-only and lives in memory for the
current session.

## Requirements

- Flutter SDK with Dart `>=3.4.0 <4.0.0` (Flutter 3.22 or newer recommended).
- A running SignSpace backend (see `documentation/API_CONTRACT.md`).

## Setup

```bash
cd frontend/mobile
flutter pub get
```

If this checkout does not contain platform folders, generate them once without
replacing the existing Dart sources:

```bash
flutter create --platforms=android,ios .
flutter pub get
```

Run the analysis and the app:

```bash
flutter analyze
flutter run
```

### Backend URLs

Defaults are compiled in (`http://localhost:8000` and `ws://localhost:8000`)
and can be overridden at build/run time:

```bash
flutter run \
  --dart-define=SIGSPACE_API_BASE_URL=http://10.0.2.2:8000 \
  --dart-define=SIGSPACE_WS_BASE_URL=ws://10.0.2.2:8000
```

Use `10.0.2.2` for the host machine from the Android emulator, and `localhost`
from the iOS simulator. A physical device must be able to reach the backend on
the network. Use HTTPS/WSS for any non-local deployment.

## Camera permissions

**Android** — `flutter create` adds a debug manifest permission, but release
builds need an explicit entry in `android/app/src/main/AndroidManifest.xml`:

```xml
<uses-permission android:name="android.permission.CAMERA" />
```

**iOS** — add a usage description to `ios/Runner/Info.plist`:

```xml
<key>NSCameraUsageDescription</key>
<string>SignSpace uses the camera to translate sign language in real time. Frames are processed in memory and are not saved.</string>
```

If permission is denied, the app shows an explicit permission-denied state with
a Retry action; it does not silently degrade to fake results.

## Behaviour notes

- Health and model availability are checked before a session is created. When
  the backend reports `unavailable` checkpoints, the UI states plainly that no
  verified model is loaded and no translations are shown.
- `insufficient_input` notices from the server are surfaced verbatim.
- Text-to-speech uses `flutter_tts` on-device and is off by default; it only
  speaks text actually received in a `translation` message.
- Frames are captured at ~8 fps as JPEG, base64-encoded, sent in memory, and
  the temporary file from `takePicture()` is deleted immediately.
## Authentication

`AuthService` initializes Firebase Authentication, offers email/password
sign-in and registration in `AuthPanel`, and forwards a real ID token to
`TranslationService.setAuthToken()` for the authenticated
`GET/PUT /api/v1/me/settings` and history endpoints. Translation itself does
not require an account.

To enable it, add your Firebase platform configuration files
(`android/app/google-services.json` and `ios/Runner/GoogleService-Info.plist`,
or run `flutterfire configure`) before building. Without them the panel
reports that sign-in is unavailable; it never fabricates a user or token.

## Verification limitation

The Flutter SDK was **not available** in the build environment where this code
was produced. The sources were written to be idiomatic and compile-plausible,
but they have **not** been compiled, analyzed with `flutter analyze`, or run on
a device/emulator here. Run the commands above in an environment with Flutter
installed before relying on this client.
