import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../config.dart';
import '../models/session.dart';

/// Typed failures for all REST calls.
abstract class ApiException implements Exception {
  const ApiException(this.message);

  final String message;

  @override
  String toString() => '$runtimeType: $message';
}

/// The device could not reach the backend (DNS, socket, TLS, etc.).
class ApiNetworkException extends ApiException {
  const ApiNetworkException(String message) : super(message);
}

/// The REST call exceeded [Config.requestTimeout].
class ApiTimeoutException extends ApiException {
  const ApiTimeoutException(String message) : super(message);
}

/// A non-2xx HTTP response.
class ApiHttpException extends ApiException {
  const ApiHttpException(this.statusCode, String message) : super(message);

  final int statusCode;
}

/// `404` from a session endpoint: the session is missing or expired.
class SessionNotFoundException extends ApiHttpException {
  const SessionNotFoundException(String message) : super(404, message);
}

/// `401`/`403` from an authenticated endpoint.
class ApiAuthException extends ApiHttpException {
  const ApiAuthException(int statusCode, String message) : super(statusCode, message);
}

/// The backend returned a body that did not match the contract.
class ApiParseException extends ApiException {
  const ApiParseException(String message) : super(message);
}

/// REST client for the endpoints documented in `documentation/API_CONTRACT.md`.
class ApiClient {
  ApiClient({http.Client? client, String? baseUrl})
      : _client = client ?? http.Client(),
        baseUrl = baseUrl ?? Config.apiBaseUrl;

  final http.Client _client;
  final String baseUrl;

  /// `GET /api/v1/health`
  Future<HealthResponse> getHealth() async {
    final body = await _request('GET', '/api/v1/health');
    return HealthResponse.fromJson(_asMap(body));
  }

  /// `GET /api/v1/models`
  Future<ModelsResponse> getModels() async {
    final body = await _request('GET', '/api/v1/models');
    return ModelsResponse.fromJson(_asMap(body));
  }

  /// `POST /api/v1/sessions` — normal flow always uses `language_mode: auto`.
  Future<Session> createSession({
    required String languageMode,
    required bool ttsEnabled,
    String? token,
  }) async {
    final body = await _request(
      'POST',
      '/api/v1/sessions',
      token: token,
      body: <String, dynamic>{
        'language_mode': languageMode,
        'tts_enabled': ttsEnabled,
      },
    );
    return Session.fromJson(_asMap(body));
  }

  /// `GET /api/v1/sessions/{session_id}`
  Future<Session> getSession(String sessionId, {String? token}) async {
    final body = await _request(
      'GET',
      '/api/v1/sessions/${Uri.encodeComponent(sessionId)}',
      token: token,
    );
    return Session.fromJson(_asMap(body));
  }

  /// `DELETE /api/v1/sessions/{session_id}` — responds with 204 No Content.
  Future<void> deleteSession(String sessionId, {String? token}) async {
    await _request(
      'DELETE',
      '/api/v1/sessions/${Uri.encodeComponent(sessionId)}',
      token: token,
      expectBody: false,
    );
  }

  /// `GET /api/v1/me/settings` — requires a Firebase ID token.
  Future<UserSettings> getSettings(String token) async {
    final body = await _request('GET', '/api/v1/me/settings', token: token);
    return UserSettings.fromJson(_asMap(body));
  }

  /// `PUT /api/v1/me/settings` — requires a Firebase ID token.
  Future<UserSettings> updateSettings(String token, UserSettings settings) async {
    final body = await _request(
      'PUT',
      '/api/v1/me/settings',
      token: token,
      body: settings.toJson(),
    );
    return UserSettings.fromJson(_asMap(body));
  }

  /// `POST /api/v1/me/history` — text only, requires an authenticated user with
  /// `save_history: true`. The backend rejects the call without consent.
  Future<HistoryEntry> createHistoryEntry(
    String token, {
    required String text,
    required String language,
    required double confidence,
    String? sessionId,
  }) async {
    final body = await _request(
      'POST',
      '/api/v1/me/history',
      token: token,
      body: <String, dynamic>{
        'text': text,
        'language': language,
        'confidence': confidence,
        if (sessionId != null && sessionId.isNotEmpty) 'session_id': sessionId,
      },
    );
    return HistoryEntry.fromJson(_asMap(body));
  }

  /// `GET /api/v1/me/history` — requires a Firebase ID token.
  ///
  /// Only text is returned; the backend never persists video frames.
  Future<List<HistoryEntry>> getHistory(
    String token, {
    int limit = 50,
    int offset = 0,
  }) async {
    final body = await _request(
      'GET',
      '/api/v1/me/history',
      token: token,
      query: <String, String>{
        'limit': '$limit',
        'offset': '$offset',
      },
    );
    if (body is! List) {
      throw const ApiParseException('History response must be a JSON array.');
    }
    return body
        .map((item) => HistoryEntry.fromJson(_asMap(item)))
        .toList(growable: false);
  }

  /// `DELETE /api/v1/me/history/{id}` — requires a Firebase ID token.
  Future<void> deleteHistoryEntry(String token, String id) async {
    await _request(
      'DELETE',
      '/api/v1/me/history/${Uri.encodeComponent(id)}',
      token: token,
      expectBody: false,
    );
  }

  void close() => _client.close();

  Future<Object?> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    String? token,
    Map<String, String>? query,
    bool expectBody = true,
  }) async {
    final uri = Uri.parse('${Config.normalizeBaseUrl(baseUrl)}$path').replace(
      queryParameters: query,
    );
    final headers = <String, String>{
      'Accept': 'application/json',
      'Content-Type': 'application/json',
      if (token != null && token.isNotEmpty) 'Authorization': 'Bearer $token',
    };

    final Future<http.Response> pending;
    if (method == 'GET') {
      pending = _client.get(uri, headers: headers);
    } else if (method == 'POST') {
      pending = _client.post(uri, headers: headers, body: jsonEncode(body ?? const <String, dynamic>{}));
    } else if (method == 'PUT') {
      pending = _client.put(uri, headers: headers, body: jsonEncode(body ?? const <String, dynamic>{}));
    } else if (method == 'DELETE') {
      pending = _client.delete(uri, headers: headers);
    } else {
      throw ArgumentError.value(method, 'method', 'Unsupported HTTP method');
    }

    late final http.Response response;
    try {
      response = await pending.timeout(Config.requestTimeout);
    } on TimeoutException {
      throw ApiTimeoutException('The backend did not respond in time ($path).');
    } on http.ClientException catch (error) {
      throw ApiNetworkException('Cannot reach the backend: ${error.message}');
    } on Object catch (error) {
      throw ApiNetworkException('Cannot reach the backend: $error');
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      if (!expectBody || response.body.trim().isEmpty) return null;
      try {
        return jsonDecode(response.body);
      } on FormatException catch (error) {
        throw ApiParseException('Invalid JSON from $path: ${error.message}');
      }
    }

    final message = _errorMessage(response.body, path);
    if (response.statusCode == 404 && path.contains('/api/v1/sessions/')) {
      throw SessionNotFoundException(message);
    }
    if (response.statusCode == 401 || response.statusCode == 403) {
      throw ApiAuthException(response.statusCode, message);
    }
    throw ApiHttpException(response.statusCode, message);
  }
}

/// Health payload from `GET /api/v1/health`.
class HealthResponse {
  const HealthResponse({
    required this.status,
    this.version,
    this.timestamp,
    this.services = const <String, ServiceState>{},
  });

  final String status;
  final String? version;
  final DateTime? timestamp;
  final Map<String, ServiceState> services;

  factory HealthResponse.fromJson(Map<String, dynamic> json) {
    final rawServices = json['services'];
    final services = <String, ServiceState>{};
    if (rawServices is Map) {
      rawServices.forEach((key, value) {
        services[key.toString()] = ServiceStateX.fromString(value?.toString());
      });
    }
    return HealthResponse(
      status: (json['status'] ?? '').toString(),
      version: json['version']?.toString(),
      timestamp: _parseDate(json['timestamp']),
      services: services,
    );
  }

  /// Anything other than `ok` is surfaced honestly to the user.
  bool get isOk => status == 'ok';

  List<String> get unavailableServices => services.entries
      .where((entry) => entry.value == ServiceState.unavailable)
      .map((entry) => entry.key)
      .toList(growable: false);
}

/// Model availability payload from `GET /api/v1/models`.
class ModelsResponse {
  const ModelsResponse({
    required this.languageIdentification,
    required this.recognizers,
    required this.translator,
  });

  final ComponentStatus languageIdentification;
  final List<ComponentStatus> recognizers;
  final ComponentStatus translator;

  factory ModelsResponse.fromJson(Map<String, dynamic> json) {
    return ModelsResponse(
      languageIdentification: ComponentStatus.fromJson(
        'language identification',
        _asMap(json['language_identification']),
      ),
      recognizers: (json['recognizers'] is List)
          ? (json['recognizers'] as List)
              .whereType<Map>()
              .map(
                (item) => ComponentStatus.fromJson(
                  (item['language'] ?? 'recognizer').toString(),
                  Map<String, dynamic>.from(item),
                ),
              )
              .toList(growable: false)
          : const <ComponentStatus>[],
      translator: ComponentStatus.fromJson(
        'translator',
        _asMap(json['translator']),
      ),
    );
  }

  bool get hasVerifiedRecognizer =>
      recognizers.any((item) => item.status == ServiceState.available);

  /// `unavailable` means no verified checkpoint is loaded: do not translate.
  bool get allCoreAvailable =>
      languageIdentification.status == ServiceState.available &&
      translator.status == ServiceState.available &&
      hasVerifiedRecognizer;

  List<String> get unavailableComponentNames {
    final names = <String>[];
    if (languageIdentification.status != ServiceState.available) {
      names.add('language identification');
    }
    if (!hasVerifiedRecognizer) names.add('verified sign recognizer');
    if (translator.status != ServiceState.available) names.add('translator');
    return names;
  }
}

class ComponentStatus {
  const ComponentStatus({
    required this.name,
    required this.status,
    this.architecture,
    this.checkpoint,
    this.vocabularySize,
  });

  final String name;
  final ServiceState status;
  final String? architecture;
  final String? checkpoint;
  final int? vocabularySize;

  factory ComponentStatus.fromJson(String name, Map<String, dynamic> json) {
    return ComponentStatus(
      name: name,
      status: ServiceStateX.fromString(json['status']?.toString()),
      architecture: json['architecture']?.toString(),
      checkpoint: json['checkpoint']?.toString(),
      vocabularySize: _asInt(json['vocabulary_size']),
    );
  }
}

enum ServiceState { available, unavailable, unknown }

extension ServiceStateX on ServiceState {
  static ServiceState fromString(String? value) {
    switch (value) {
      case 'available':
        return ServiceState.available;
      case 'unavailable':
        return ServiceState.unavailable;
      default:
        return ServiceState.unknown;
    }
  }

  bool get isAvailable => this == ServiceState.available;
}

/// `GET/PUT /api/v1/me/settings` payload.
class UserSettings {
  const UserSettings({
    required this.ttsEnabled,
    required this.ttsVoice,
    required this.saveHistory,
    required this.showConfidence,
  });

  final bool ttsEnabled;
  final String ttsVoice;
  final bool saveHistory;
  final bool showConfidence;

  static const UserSettings defaults = UserSettings(
    ttsEnabled: false,
    ttsVoice: 'en-US',
    saveHistory: false,
    showConfidence: true,
  );

  factory UserSettings.fromJson(Map<String, dynamic> json) {
    return UserSettings(
      ttsEnabled: _asBool(json['tts_enabled']) ?? false,
      ttsVoice: (json['tts_voice'] ?? 'en-US').toString(),
      saveHistory: _asBool(json['save_history']) ?? false,
      showConfidence: _asBool(json['show_confidence']) ?? true,
    );
  }

  Map<String, dynamic> toJson() => <String, dynamic>{
        'tts_enabled': ttsEnabled,
        'tts_voice': ttsVoice,
        'save_history': saveHistory,
        'show_confidence': showConfidence,
      };

  UserSettings copyWith({
    bool? ttsEnabled,
    String? ttsVoice,
    bool? saveHistory,
    bool? showConfidence,
  }) {
    return UserSettings(
      ttsEnabled: ttsEnabled ?? this.ttsEnabled,
      ttsVoice: ttsVoice ?? this.ttsVoice,
      saveHistory: saveHistory ?? this.saveHistory,
      showConfidence: showConfidence ?? this.showConfidence,
    );
  }
}

/// A text-only history row from `GET /api/v1/me/history`.
class HistoryEntry {
  const HistoryEntry({
    required this.text,
    this.id,
    this.language,
    this.confidence,
    this.createdAt,
  });

  final String? id;
  final String text;
  final String? language;
  final double? confidence;
  final DateTime? createdAt;

  factory HistoryEntry.fromJson(Map<String, dynamic> json) {
    return HistoryEntry(
      id: json['id']?.toString(),
      text: (json['text'] ?? json['translation'] ?? '').toString(),
      language: (json['language'] ?? json['language_mode'])?.toString(),
      confidence: _asDouble(json['confidence']),
      createdAt: _parseDate(json['created_at'] ?? json['timestamp'] ?? json['createdAt']),
    );
  }
}

Map<String, dynamic> _asMap(Object? value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) return Map<String, dynamic>.from(value);
  throw const ApiParseException('Expected a JSON object in the response.');
}

String _errorMessage(String body, String path) {
  try {
    final decoded = jsonDecode(body);
    if (decoded is Map) {
      final message = decoded['message'] ?? decoded['detail'] ?? decoded['error'];
      if (message != null) return message.toString();
    }
  } on FormatException {
    // Fall through to the raw body.
  }
  final trimmed = body.trim();
  if (trimmed.isEmpty) return 'Request to $path failed.';
  return trimmed.length > 160 ? '${trimmed.substring(0, 160)}…' : trimmed;
}

bool? _asBool(Object? value) {
  if (value is bool) return value;
  if (value is String) {
    if (value.toLowerCase() == 'true') return true;
    if (value.toLowerCase() == 'false') return false;
  }
  return null;
}

int? _asInt(Object? value) {
  if (value is num) return value.toInt();
  if (value is String) return int.tryParse(value);
  return null;
}

double? _asDouble(Object? value) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value);
  return null;
}

DateTime? _parseDate(Object? value) {
  if (value == null) return null;
  if (value is DateTime) return value;
  if (value is String) return DateTime.tryParse(value);
  return null;
}
