import 'dart:async';

import 'package:firebase_auth/firebase_auth.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';

/// Firebase Authentication state for the mobile client.
///
/// If the platform Firebase configuration files are absent, initialization
/// fails with an explicit message and the UI shows that sign-in is
/// unavailable. No anonymous or simulated user is ever created.
class AuthService extends ChangeNotifier {
  FirebaseAuth? _auth;
  StreamSubscription<User?>? _subscription;
  User? _user;
  bool _initialized = false;
  bool _initializing = false;
  bool _disposed = false;
  String? _error;

  /// Called with a real ID token (or null on sign-out) so REST clients can
  /// attach it to authenticated requests.
  void Function(String? token)? onTokenChanged;

  bool get configured => _auth != null;
  bool get isSignedIn => _user != null;
  bool get isInitializing => _initializing;
  String? get email => _user?.email;
  String? get error => _error;
  User? get currentUser => _user;

  Future<void> initialize() async {
    if (_disposed || _initialized || _initializing) return;
    _initializing = true;
    _error = null;
    _notify();

    try {
      await Firebase.initializeApp();
      final auth = FirebaseAuth.instance;
      _auth = auth;
      _initialized = true;
      _subscription = auth.authStateChanges().listen(_handleUser);
      await _handleUser(auth.currentUser);
    } on Object catch (error) {
      _error = 'Firebase Authentication is not configured on this device: $error';
      _initialized = true;
    } finally {
      _initializing = false;
      _notify();
    }
  }

  Future<void> _handleUser(User? user) async {
    if (_disposed) return;
    _user = user;
    String? token;
    if (user != null) {
      try {
        token = await user.getIdToken();
      } on Object {
        token = null;
      }
    }
    if (_disposed) return;
    onTokenChanged?.call(token);
    _notify();
  }

  /// Returns a current Firebase ID token, or null when signed out.
  Future<String?> idToken() async {
    final user = _user;
    if (user == null) return null;
    try {
      return await user.getIdToken();
    } on Object {
      return null;
    }
  }

  Future<bool> signIn(String email, String password) async {
    final auth = _auth;
    if (auth == null) return false;
    _error = null;
    _notify();
    try {
      await auth.signInWithEmailAndPassword(
        email: email.trim(),
        password: password,
      );
      return true;
    } on FirebaseAuthException catch (error) {
      _error = _describe(error.code);
      _notify();
      return false;
    }
  }

  Future<bool> register(String email, String password) async {
    final auth = _auth;
    if (auth == null) return false;
    _error = null;
    _notify();
    try {
      await auth.createUserWithEmailAndPassword(
        email: email.trim(),
        password: password,
      );
      return true;
    } on FirebaseAuthException catch (error) {
      _error = _describe(error.code);
      _notify();
      return false;
    }
  }

  Future<void> signOut() async {
    final auth = _auth;
    if (auth == null) return;
    try {
      await auth.signOut();
    } on FirebaseAuthException catch (error) {
      _error = _describe(error.code);
      _notify();
    }
  }

  String _describe(String code) {
    switch (code) {
      case 'invalid-email':
        return 'Enter a valid email address.';
      case 'weak-password':
        return 'Use a password of at least six characters.';
      case 'email-already-in-use':
        return 'An account already exists for that email.';
      case 'invalid-credential':
      case 'wrong-password':
      case 'user-not-found':
        return 'The email or password is incorrect.';
      case 'too-many-requests':
        return 'Too many attempts. Wait a moment and try again.';
      default:
        return 'Authentication failed ($code).';
    }
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    onTokenChanged = null;
    _subscription?.cancel();
    _subscription = null;
    super.dispose();
  }
}
