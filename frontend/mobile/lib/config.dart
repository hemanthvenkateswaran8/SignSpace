/// Build-time configuration for the SignSpace mobile client.
///
/// Values can be overridden with `--dart-define`, for example:
///
/// ```bash
/// flutter run \
///   --dart-define=SIGSPACE_API_BASE_URL=http://10.0.2.2:8000 \
///   --dart-define=SIGSPACE_WS_BASE_URL=ws://10.0.2.2:8000
/// ```
class Config {
  const Config._();

  /// Base REST URL, matching `SIGSPACE_API_BASE_URL` in the API contract.
  static const String apiBaseUrl = String.fromEnvironment(
    'SIGSPACE_API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );

  /// Base WebSocket URL, matching `SIGSPACE_WS_BASE_URL` in the API contract.
  static const String wsBaseUrl = String.fromEnvironment(
    'SIGSPACE_WS_BASE_URL',
    defaultValue: 'ws://localhost:8000',
  );

  /// Frames per second sent to the backend (the contract example uses 10).
  static const int frameRate = 8;

  /// JPEG quality advertised to the backend in the `config` message.
  static const int jpegQuality = 70;

  /// Interval used for the local frame timer (~8 fps).
  static const Duration frameInterval = Duration(milliseconds: 125);

  /// Timeout applied to REST calls.
  static const Duration requestTimeout = Duration(seconds: 10);

  /// Keep-alive ping interval for the translation socket.
  static const Duration pingInterval = Duration(seconds: 20);

  /// Upper bound for WebSocket reconnect backoff.
  static const int maxReconnectDelaySeconds = 30;

  /// Output locale for on-device text-to-speech (not sign-language selection).
  static const String ttsLocale = 'en-US';

  /// Maximum number of text-only entries kept in the in-memory session log.
  static const int maxSessionHistoryEntries = 100;

  /// Removes trailing slashes so `path` can always start with a single `/`.
  static String normalizeBaseUrl(String url) => url.replaceAll(RegExp(r'/+$'), '');
}
