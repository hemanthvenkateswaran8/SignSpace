/// Session object returned by `/api/v1/sessions` in the API contract.
class Session {
  const Session({
    required this.sessionId,
    required this.languageMode,
    required this.status,
    this.createdAt,
    this.expiresAt,
  });

  final String sessionId;
  final String languageMode;
  final SessionStatus status;
  final DateTime? createdAt;
  final DateTime? expiresAt;

  factory Session.fromJson(Map<String, dynamic> json) {
    return Session(
      sessionId: (json['session_id'] ?? json['id'] ?? '').toString(),
      languageMode: (json['language_mode'] ?? 'auto').toString(),
      status: SessionStatusX.fromWire(json['status']?.toString()),
      createdAt: _parseDate(json['created_at']),
      expiresAt: _parseDate(json['expires_at']),
    );
  }

  bool get isActive => status == SessionStatus.active;

  Map<String, dynamic> toJson() => <String, dynamic>{
        'session_id': sessionId,
        'language_mode': languageMode,
        'status': status.wireName,
        if (createdAt != null) 'created_at': createdAt!.toIso8601String(),
        if (expiresAt != null) 'expires_at': expiresAt!.toIso8601String(),
      };

  @override
  String toString() => 'Session($sessionId, $languageMode, ${status.wireName})';
}

enum SessionStatus { active, paused, stopped, expired, unknown }

extension SessionStatusX on SessionStatus {
  static SessionStatus fromWire(String? value) {
    switch (value) {
      case 'active':
        return SessionStatus.active;
      case 'paused':
        return SessionStatus.paused;
      case 'stopped':
        return SessionStatus.stopped;
      case 'expired':
        return SessionStatus.expired;
      default:
        return SessionStatus.unknown;
    }
  }

  String get wireName => switch (this) {
        SessionStatus.active => 'active',
        SessionStatus.paused => 'paused',
        SessionStatus.stopped => 'stopped',
        SessionStatus.expired => 'expired',
        SessionStatus.unknown => 'unknown',
      };
}

DateTime? _parseDate(Object? value) {
  if (value == null) return null;
  if (value is DateTime) return value;
  if (value is String) return DateTime.tryParse(value);
  return null;
}
