import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import '../config.dart';
import '../models/session.dart';
import '../models/translation_event.dart';
import 'api_client.dart';

/// Camera lifecycle states, including an explicit permission-denied state.
enum CameraState { unknown, initializing, ready, denied, unavailable }

/// Lifecycle of the translation WebSocket/session.
enum TranslationConnectionState {
  idle,
  starting,
  connecting,
  connected,
  reconnecting,
  stopped,
  failed,
}

/// A text-only entry kept in memory for the current session.
class SessionTranslation {
  const SessionTranslation({
    required this.text,
    required this.language,
    required this.confidence,
    required this.receivedAt,
  });

  final String text;
  final SignLanguage? language;
  final double? confidence;
  final DateTime receivedAt;
}

/// Owns the camera, REST session lifecycle, WebSocket, frame capture and TTS.
///
/// The service never invents recognition text: [latestTranslation] and
/// [sessionHistory] are only populated from server `translation` events.
class TranslationService extends ChangeNotifier {
  TranslationService({ApiClient? apiClient})
      : _apiClient = apiClient ?? ApiClient(),
        _ownsApiClient = apiClient == null;

  final ApiClient _apiClient;
  final bool _ownsApiClient;
  final FlutterTts _tts = FlutterTts();

  CameraController? _controller;
  WebSocketChannel? _channel;
  StreamSubscription<dynamic>? _channelSubscription;
  Timer? _frameTimer;
  Timer? _pingTimer;
  Future<void>? _initializeFuture;

  Session? _session;
  String? _authToken;
  int _generation = 0;
  int _sequence = 0;
  int _reconnectAttempts = 0;
  bool _capturing = false;
  bool _reconnectScheduled = false;
  bool _intentionalStop = false;
  bool _disposed = false;

  CameraState _cameraState = CameraState.unknown;
  String? _cameraMessage;
  TranslationConnectionState _connectionState = TranslationConnectionState.idle;
  String? _connectionMessage;
  String? _serverStatus;
  bool _paused = false;
  bool _ttsEnabled = false;
  bool _showConfidence = true;
  bool _backendUnavailable = false;
  String? _backendMessage;
  bool _modelUnavailable = false;
  String? _modelMessage;
  bool _insufficientInput = false;
  NoticeEvent? _notice;
  String? _lastErrorMessage;
  DateTime? _lastPongAt;
  TranslationResultEvent? _latestTranslation;
  final List<SessionTranslation> _history = <SessionTranslation>[];

  // ---------------------------------------------------------------------------
  // Public state
  // ---------------------------------------------------------------------------

  CameraController? get cameraController => _controller;
  CameraState get cameraState => _cameraState;
  String? get cameraMessage => _cameraMessage;
  TranslationConnectionState get connectionState => _connectionState;
  String? get connectionMessage => _connectionMessage;
  String? get serverStatus => _serverStatus;
  bool get isConnected => _connectionState == TranslationConnectionState.connected;
  bool get isPaused => _paused;
  bool get isTtsEnabled => _ttsEnabled;
  bool get showConfidence => _showConfidence;
  bool get backendUnavailable => _backendUnavailable;
  String? get backendMessage => _backendMessage;
  bool get modelUnavailable => _modelUnavailable;
  String? get modelMessage => _modelMessage;
  bool get insufficientInput => _insufficientInput;
  NoticeEvent? get notice => _notice;
  String? get lastErrorMessage => _lastErrorMessage;
  DateTime? get lastPongAt => _lastPongAt;
  Session? get session => _session;
  TranslationResultEvent? get latestTranslation => _latestTranslation;
  List<SessionTranslation> get sessionHistory => List<SessionTranslation>.unmodifiable(_history);

  bool get isBusy =>
      _connectionState == TranslationConnectionState.starting ||
      _connectionState == TranslationConnectionState.connecting ||
      _connectionState == TranslationConnectionState.reconnecting;

  bool get canStart =>
      _cameraState == CameraState.ready &&
      !_backendUnavailable &&
      !_modelUnavailable &&
      !isBusy &&
      _connectionState != TranslationConnectionState.connected;

  // ---------------------------------------------------------------------------
  // Configuration / authentication
  // ---------------------------------------------------------------------------

  /// Optional Firebase ID token; normal translation works without it.
  void setAuthToken(String? token) => _authToken = token;

  void setShowConfidence(bool value) {
    _showConfidence = value;
    _notify();
  }

  /// TTS is off by default and only speaks actual server translations.
  Future<void> setTtsEnabled(bool enabled) async {
    _ttsEnabled = enabled;
    if (!enabled) _tts.stop();
    _sendConfig();
    _notify();
  }

  /// Loads user settings from the authenticated endpoint into local toggles.
  Future<void> applyRemoteSettings(String token) async {
    final settings = await _apiClient.getSettings(token);
    _ttsEnabled = settings.ttsEnabled;
    _showConfidence = settings.showConfidence;
    _sendConfig();
    _notify();
  }

  /// Remote history is text-only and requires explicit consent/auth.
  Future<List<HistoryEntry>> fetchRemoteHistory(
    String token, {
    int limit = 50,
    int offset = 0,
  }) {
    return _apiClient.getHistory(token, limit: limit, offset: offset);
  }

  // ---------------------------------------------------------------------------
  // Lifecycle
  // ---------------------------------------------------------------------------

  /// Checks backend health/model availability and initializes the camera.
  Future<void> initialize() {
    final pending = _initializeFuture;
    if (pending != null) return pending;
    final future = _initializeInternal();
    _initializeFuture = future;
    return future.whenComplete(() {
      if (identical(_initializeFuture, future)) _initializeFuture = null;
    });
  }

  Future<void> _initializeInternal() async {
    if (_disposed) return;
    _cameraState = CameraState.initializing;
    _cameraMessage = null;
    _backendUnavailable = false;
    _backendMessage = null;
    _modelUnavailable = false;
    _modelMessage = null;
    _notify();

    try {
      final health = await _apiClient.getHealth();
      if (!health.isOk) {
        _backendUnavailable = true;
        _backendMessage = health.status == 'degraded'
            ? 'The backend is degraded and cannot translate reliably right now.'
            : 'The backend reported status "${health.status}".';
        _cameraState = CameraState.unavailable;
        _notify();
        return;
      }
    } on ApiException catch (error) {
      _backendUnavailable = true;
      _backendMessage = error.message;
      _cameraState = CameraState.unavailable;
      _notify();
      return;
    }
    if (_disposed) return;

    try {
      final models = await _apiClient.getModels();
      if (!models.allCoreAvailable) {
        _modelUnavailable = true;
        _modelMessage =
            'No verified checkpoint is loaded (${models.unavailableComponentNames.join(', ')}). '
            'No translations will be shown or invented.';
        _cameraState = CameraState.unknown;
        _notify();
        return;
      }
    } on ApiException catch (error) {
      _backendUnavailable = true;
      _backendMessage = error.message;
      _cameraState = CameraState.unavailable;
      _notify();
      return;
    }
    if (_disposed) return;

    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) {
        _cameraState = CameraState.unavailable;
        _cameraMessage = 'No camera was found on this device.';
        _notify();
        return;
      }
      final camera = cameras.firstWhere(
        (item) => item.lensDirection == CameraLensDirection.front,
        orElse: () => cameras.first,
      );
      final controller = CameraController(
        camera,
        ResolutionPreset.medium,
        enableAudio: false,
        imageFormatGroup: ImageFormatGroup.jpeg,
      );
      await controller.initialize();
      if (_disposed) {
        controller.dispose();
        return;
      }
      _controller = controller;
      _cameraState = CameraState.ready;
    } on CameraException catch (error) {
      final code = (error.code + ' ${error.description ?? ''}').toLowerCase();
      final denied = code.contains('denied') ||
          code.contains('restricted') ||
          code.contains('permission');
      _cameraState = denied ? CameraState.denied : CameraState.unavailable;
      _cameraMessage = denied
          ? 'Camera access is denied. Enable it in your device settings, then tap Retry.'
          : (error.description ?? 'The camera could not be initialized.');
      _controller?.dispose();
      _controller = null;
    } on Object catch (error) {
      _cameraState = CameraState.unavailable;
      _cameraMessage = 'The camera could not be initialized: $error';
      _controller?.dispose();
      _controller = null;
    }
    _notify();
  }

  /// Creates an `auto` session, connects the socket and starts frame capture.
  Future<bool> start() async {
    if (_disposed) return false;
    if (_connectionState == TranslationConnectionState.connected ||
        _connectionState == TranslationConnectionState.starting) {
      return true;
    }

    await initialize();
    if (_cameraState != CameraState.ready || _backendUnavailable || _modelUnavailable) {
      _notify();
      return false;
    }

    _intentionalStop = false;
    final generation = ++_generation;
    _connectionState = TranslationConnectionState.starting;
    _connectionMessage = null;
    _notify();

    try {
      final session = await _apiClient.createSession(
        languageMode: 'auto',
        ttsEnabled: _ttsEnabled,
        token: _authToken,
      );
      if (_disposed || generation != _generation) return false;
      _session = session;
      await _connect();
      if (_disposed || generation != _generation) return false;
      _startFrameTimer();
      _startPingTimer();
      return true;
    } on ApiException catch (error) {
      _backendUnavailable = true;
      _backendMessage = error.message;
      _connectionState = TranslationConnectionState.failed;
      _connectionMessage = error.message;
      _notify();
      return false;
    }
  }

  Future<void> _connect() async {
    final session = _session;
    if (session == null) return;
    await _closeChannel();
    if (_disposed) return;

    final token = _authToken;
    final uri = Uri.parse(
      '${Config.normalizeBaseUrl(Config.wsBaseUrl)}/ws/v1/translate',
    ).replace(
      queryParameters: <String, dynamic>{
        'session_id': session.sessionId,
        if (token != null && token.isNotEmpty) 'token': token,
      },
    );

    final channel = WebSocketChannel.connect(uri);
    _channel = channel;
    _sendConfig();
    _channelSubscription = channel.stream.listen(
      _onMessage,
      onError: _onChannelError,
      onDone: _onChannelDone,
      cancelOnError: false,
    );
    _connectionState = TranslationConnectionState.connected;
    _connectionMessage = null;
    _notify();
  }

  void pause() {
    if (!isConnected || _paused) return;
    _paused = true;
    _stopFrameTimer();
    _sendControl('pause');
    _notify();
  }

  void resume() {
    if (!isConnected || !_paused) return;
    _paused = false;
    _startFrameTimer();
    _sendControl('resume');
    _notify();
  }

  void reset() {
    _sendControl('reset');
    _sequence = 0;
    _latestTranslation = null;
    _notice = null;
    _insufficientInput = false;
    _lastErrorMessage = null;
    _history.clear();
    _notify();
  }

  Future<void> stop() async {
    _intentionalStop = true;
    final generation = ++_generation;
    _stopFrameTimer();
    _stopPingTimer();
    _paused = false;
    _sendControl('stop');

    // Give the stop control frame a chance to flush before closing.
    await Future<void>.delayed(const Duration(milliseconds: 120));
    await _closeChannel();

    final session = _session;
    _session = null;
    if (session != null && !_disposed) {
      try {
        await _apiClient.deleteSession(session.sessionId, token: _authToken);
      } on ApiException {
        // Best effort: the backend expires sessions on its own.
      }
    }
    _tts.stop();
    if (!_disposed && generation == _generation) {
      _connectionState = TranslationConnectionState.stopped;
      _serverStatus = null;
      _notify();
    }
  }

  /// Recreates the session after a fatal error or a permission fix.
  Future<void> retry() async {
    await stop();
    await start();
  }

  void clearHistory() {
    _history.clear();
    _notify();
  }

  // ---------------------------------------------------------------------------
  // WebSocket messages
  // ---------------------------------------------------------------------------

  void _sendConfig() {
    _safeSend(<String, dynamic>{
      'type': 'config',
      'fps': Config.frameRate,
      'jpeg_quality': Config.jpegQuality,
      'tts_enabled': _ttsEnabled,
    });
  }

  void _sendControl(String action) {
    _safeSend(<String, dynamic>{'type': 'control', 'action': action});
  }

  void _safeSend(Map<String, dynamic> message) {
    final channel = _channel;
    if (channel == null) return;
    try {
      channel.sink.add(jsonEncode(message));
    } on Object {
      // The socket may be closing; reconnect logic handles the rest.
    }
  }

  void _onMessage(dynamic raw) {
    if (_disposed) return;
    final event = TranslationEvent.tryParse(raw);
    if (event == null) return;

    if (event is TranslationResultEvent) {
      _latestTranslation = event;
      _serverStatus = event.sessionStatus;
      if (event.hasText && event.isFinal) {
        _history.add(
          SessionTranslation(
            text: event.text,
            language: event.language,
            confidence: event.confidence,
            receivedAt: event.timestamp ?? DateTime.now(),
          ),
        );
        if (_history.length > Config.maxSessionHistoryEntries) {
          _history.removeAt(0);
        }
        if (_ttsEnabled) unawaited(_speak(event.text));
      }
      _insufficientInput = false;
      _notice = null;
      _notify();
      return;
    }

    if (event is StatusEvent) {
      _serverStatus = event.status;
      _paused = event.isPaused;
      _notify();
      return;
    }

    if (event is NoticeEvent) {
      _notice = event;
      _insufficientInput = event.isInsufficientInput;
      _notify();
      return;
    }

    if (event is TranslationErrorEvent) {
      final message = event.message.isNotEmpty
          ? event.message
          : 'The backend rejected the translation request.';
      switch (event.code) {
        case ErrorCode.modelUnavailable:
          _modelUnavailable = true;
          _modelMessage =
              '$message No verified checkpoint is loaded, so no translations will be shown.';
          _stopFrameTimer();
          break;
        case ErrorCode.processingUnavailable:
          _backendUnavailable = true;
          _backendMessage = message;
          _stopFrameTimer();
          break;
        case ErrorCode.invalidMessage:
        case ErrorCode.unknown:
          _lastErrorMessage = message;
          break;
      }
      _notify();
      return;
    }

    if (event is PongEvent) {
      _lastPongAt = DateTime.now();
    }
  }

  void _onChannelError(Object error, StackTrace stackTrace) {
    if (_disposed || _intentionalStop) return;
    _connectionMessage = 'Translation connection error: $error';
    _notify();
    _scheduleReconnect();
  }

  void _onChannelDone() {
    if (_disposed || _intentionalStop) return;
    _connectionMessage = 'The translation connection closed.';
    _notify();
    _scheduleReconnect();
  }

  void _scheduleReconnect() {
    if (_disposed || _intentionalStop || _reconnectScheduled) return;
    _reconnectScheduled = true;
    _stopFrameTimer();
    _connectionState = TranslationConnectionState.reconnecting;
    _notify();

    final generation = _generation;
    final exponent = math.min(_reconnectAttempts, 5);
    _reconnectAttempts++;
    final delay = Duration(
      seconds: math.min(Config.maxReconnectDelaySeconds, 1 << exponent),
    );

    unawaited(Future<void>.delayed(delay, () async {
      if (_disposed || _intentionalStop || generation != _generation) {
        _reconnectScheduled = false;
        return;
      }
      await _closeChannel();
      if (_disposed || _intentionalStop || generation != _generation) {
        _reconnectScheduled = false;
        return;
      }
      try {
        final current = _session;
        if (current == null) {
          final created = await _apiClient.createSession(
            languageMode: 'auto',
            ttsEnabled: _ttsEnabled,
            token: _authToken,
          );
          _session = created;
        } else {
          _session = await _apiClient.getSession(
            current.sessionId,
            token: _authToken,
          );
        }
        await _connect();
        if (_reconnectAttempts > 0) {
          _startFrameTimer();
          _startPingTimer();
          _reconnectAttempts = 0;
        }
        _reconnectScheduled = false;
      } on SessionNotFoundException {
        _session = null;
        _reconnectScheduled = false;
        unawaited(start());
      } on ApiException catch (error) {
        _backendUnavailable = true;
        _backendMessage = error.message;
        _connectionState = TranslationConnectionState.failed;
        _connectionMessage = error.message;
        _reconnectScheduled = false;
        _notify();
        _scheduleReconnect();
      }
    }));
  }

  // ---------------------------------------------------------------------------
  // Frame capture (in memory only)
  // ---------------------------------------------------------------------------

  void _startFrameTimer() {
    _frameTimer?.cancel();
    _frameTimer = Timer.periodic(Config.frameInterval, (_) {
      unawaited(_captureFrame());
    });
  }

  void _stopFrameTimer() {
    _frameTimer?.cancel();
    _frameTimer = null;
  }

  void _startPingTimer() {
    _pingTimer?.cancel();
    _pingTimer = Timer.periodic(Config.pingInterval, (_) {
      _safeSend(<String, dynamic>{'type': 'ping'});
    });
  }

  void _stopPingTimer() {
    _pingTimer?.cancel();
    _pingTimer = null;
  }

  Future<void> _captureFrame() async {
    final controller = _controller;
    final channel = _channel;
    if (controller == null ||
        !controller.value.isInitialized ||
        channel == null ||
        _paused ||
        _capturing ||
        _intentionalStop) {
      return;
    }

    _capturing = true;
    try {
      final file = await controller.takePicture();
      final path = file.path;
      if (path.isEmpty) return;
      try {
        final bytes = await File(path).readAsBytes();
        if (_disposed || _intentionalStop || _paused || _channel != channel) return;
        final sequence = ++_sequence;
        _safeSend(<String, dynamic>{
          'type': 'frame',
          'sequence': sequence,
          'timestamp_ms': DateTime.now().millisecondsSinceEpoch,
          'encoding': 'jpeg',
          'data': base64Encode(bytes),
        });
      } finally {
        // Never persist camera frames: delete the temporary JPEG immediately.
        try {
          final temporary = File(path);
          if (await temporary.exists()) await temporary.delete();
        } on Object {
          // Ignore cleanup failures; the OS will clear the cache eventually.
        }
      }
    } on CameraException catch (error) {
      _cameraMessage = error.description ?? 'Frame capture failed.';
      _notify();
    } on Object {
      // Transient capture failures are skipped; the next tick will try again.
    } finally {
      _capturing = false;
    }
  }

  // ---------------------------------------------------------------------------
  // Text-to-speech
  // ---------------------------------------------------------------------------

  Future<void> _speak(String text) async {
    if (_disposed || !_ttsEnabled || text.trim().isEmpty) return;
    try {
      await _tts.setLanguage(Config.ttsLocale);
      await _tts.setSpeechRate(0.5);
      await _tts.speak(text);
    } on Object {
      // TTS is best effort and must never affect translation state.
    }
  }

  // ---------------------------------------------------------------------------
  // Cleanup
  // ---------------------------------------------------------------------------

  Future<void> _closeChannel() async {
    final subscription = _channelSubscription;
    _channelSubscription = null;
    if (subscription != null) {
      try {
        await subscription.cancel();
      } on Object {
        // Already cancelled.
      }
    }
    final channel = _channel;
    _channel = null;
    if (channel != null) {
      try {
        await channel.sink.close();
      } on Object {
        // Already closed.
      }
    }
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _intentionalStop = true;
    _generation++;
    _stopFrameTimer();
    _stopPingTimer();
    _channelSubscription?.cancel();
    final channel = _channel;
    _channel = null;
    try {
      channel?.sink.close();
    } on Object {
      // Ignore close errors during disposal.
    }
    _controller?.dispose();
    _controller = null;
    _tts.stop();
    if (_ownsApiClient) _apiClient.close();
    super.dispose();
  }
}
