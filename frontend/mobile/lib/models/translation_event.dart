import 'dart:convert';

/// Typed representation of every server -> client WebSocket message defined in
/// `documentation/API_CONTRACT.md`.
abstract class TranslationEvent {
  const TranslationEvent();

  factory TranslationEvent.fromJson(Map<String, dynamic> json) {
    switch (json['type']?.toString()) {
      case 'status':
        return StatusEvent.fromJson(json);
      case 'translation':
        return TranslationResultEvent.fromJson(json);
      case 'notice':
        return NoticeEvent.fromJson(json);
      case 'error':
        return TranslationErrorEvent.fromJson(json);
      case 'pong':
        return const PongEvent();
      default:
        return UnknownEvent(type: json['type']?.toString());
    }
  }

  /// Convenience parser for the dynamic payloads delivered by the socket.
  static TranslationEvent? tryParse(Object? raw) {
    Object? decoded = raw;
    if (raw is String) {
      try {
        decoded = jsonDecode(raw);
      } on FormatException {
        return null;
      }
    } else if (raw is List<int>) {
      try {
        decoded = jsonDecode(utf8.decode(raw));
      } on FormatException {
        return null;
      }
    }
    if (decoded is! Map) return null;
    return TranslationEvent.fromJson(Map<String, dynamic>.from(decoded));
  }
}

/// `{ "type": "status", ... }`
class StatusEvent extends TranslationEvent {
  const StatusEvent({
    required this.status,
    this.sessionId,
    this.message,
  });

  final String status;
  final String? sessionId;
  final String? message;

  factory StatusEvent.fromJson(Map<String, dynamic> json) {
    return StatusEvent(
      status: (json['status'] ?? '').toString(),
      sessionId: json['session_id']?.toString(),
      message: json['message']?.toString(),
    );
  }

  bool get isPaused => status == 'paused';
  bool get isStopped => status == 'stopped';
  bool get isActive => status == 'active';
}

/// `{ "type": "translation", ... }` — always a real server result.
class TranslationResultEvent extends TranslationEvent {
  const TranslationResultEvent({
    required this.text,
    this.language,
    this.confidence,
    required this.isFinal,
    this.sessionStatus,
    this.sequence,
    this.timestamp,
  });

  final String text;
  final SignLanguage? language;
  final double? confidence;
  final bool isFinal;
  final String? sessionStatus;
  final int? sequence;
  final DateTime? timestamp;

  factory TranslationResultEvent.fromJson(Map<String, dynamic> json) {
    return TranslationResultEvent(
      text: (json['text'] ?? '').toString(),
      language: SignLanguageX.fromWire(json['language']?.toString()),
      confidence: _asDouble(json['confidence']),
      isFinal: _asBool(json['is_final']),
      sessionStatus: json['session_status']?.toString(),
      sequence: _asInt(json['sequence']),
      timestamp: _parseDate(json['timestamp']),
    );
  }

  bool get hasText => text.trim().isNotEmpty;
}

/// `{ "type": "notice", ... }`
class NoticeEvent extends TranslationEvent {
  const NoticeEvent({
    required this.code,
    required this.message,
    required this.retryable,
  });

  final NoticeCode code;
  final String message;
  final bool retryable;

  factory NoticeEvent.fromJson(Map<String, dynamic> json) {
    return NoticeEvent(
      code: NoticeCodeX.fromWire(json['code']?.toString()),
      message: (json['message'] ?? '').toString(),
      retryable: _asBool(json['retryable']),
    );
  }

  bool get isInsufficientInput => code == NoticeCode.insufficientInput;
}

/// `{ "type": "error", ... }` — e.g. `model_unavailable`.
class TranslationErrorEvent extends TranslationEvent {
  const TranslationErrorEvent({
    required this.code,
    required this.message,
    required this.retryable,
  });

  final ErrorCode code;
  final String message;
  final bool retryable;

  factory TranslationErrorEvent.fromJson(Map<String, dynamic> json) {
    return TranslationErrorEvent(
      code: ErrorCodeX.fromWire(json['code']?.toString()),
      message: (json['message'] ?? '').toString(),
      retryable: _asBool(json['retryable']),
    );
  }

  bool get isModelUnavailable => code == ErrorCode.modelUnavailable;
}

/// `{ "type": "pong" }`
class PongEvent extends TranslationEvent {
  const PongEvent();
}

/// Unknown/future message types are ignored rather than crashing the stream.
class UnknownEvent extends TranslationEvent {
  const UnknownEvent({this.type});

  final String? type;
}

enum SignLanguage { asl, isl }

extension SignLanguageX on SignLanguage {
  static SignLanguage? fromWire(String? value) {
    switch (value?.toUpperCase()) {
      case 'ASL':
        return SignLanguage.asl;
      case 'ISL':
        return SignLanguage.isl;
      default:
        return null;
    }
  }

  String get wireName => switch (this) {
        SignLanguage.asl => 'ASL',
        SignLanguage.isl => 'ISL',
      };

  String get displayName => switch (this) {
        SignLanguage.asl => 'American Sign Language',
        SignLanguage.isl => 'Indian Sign Language',
      };
}

enum NoticeCode { insufficientInput, unknown }

extension NoticeCodeX on NoticeCode {
  static NoticeCode fromWire(String? value) {
    switch (value) {
      case 'insufficient_input':
        return NoticeCode.insufficientInput;
      default:
        return NoticeCode.unknown;
    }
  }
}

enum ErrorCode { modelUnavailable, processingUnavailable, invalidMessage, unknown }

extension ErrorCodeX on ErrorCode {
  static ErrorCode fromWire(String? value) {
    switch (value) {
      case 'model_unavailable':
        return ErrorCode.modelUnavailable;
      case 'processing_unavailable':
        return ErrorCode.processingUnavailable;
      case 'invalid_message':
        return ErrorCode.invalidMessage;
      default:
        return ErrorCode.unknown;
    }
  }
}

bool _asBool(Object? value) {
  if (value is bool) return value;
  if (value is String) return value.toLowerCase() == 'true';
  return false;
}

double? _asDouble(Object? value) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value);
  return null;
}

int? _asInt(Object? value) {
  if (value is num) return value.toInt();
  if (value is String) return int.tryParse(value);
  return null;
}

DateTime? _parseDate(Object? value) {
  if (value == null) return null;
  if (value is DateTime) return value;
  if (value is String) return DateTime.tryParse(value);
  return null;
}
