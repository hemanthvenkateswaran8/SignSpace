import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/auth_service.dart';

/// Compact Firebase email/password account panel.
///
/// Sign-in is disabled and explained when Firebase is not configured; no
/// placeholder account or token is created.
class AuthPanel extends StatefulWidget {
  const AuthPanel({super.key});

  @override
  State<AuthPanel> createState() => _AuthPanelState();
}

class _AuthPanelState extends State<AuthPanel> {
  final TextEditingController _email = TextEditingController();
  final TextEditingController _password = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit(AuthService auth, bool register) async {
    if (_busy) return;
    FocusScope.of(context).unfocus();
    setState(() => _busy = true);
    final ok = register
        ? await auth.register(_email.text, _password.text)
        : await auth.signIn(_email.text, _password.text);
    if (!mounted) return;
    if (ok) _password.clear();
    setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<AuthService>(
      builder: (context, auth, _) {
        final theme = Theme.of(context);
        if (auth.isInitializing) {
          return const Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Text('Checking account service…'),
            ),
          );
        }
        if (!auth.configured) {
          return Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Text(
                auth.error ??
                    'Account sign-in is unavailable: Firebase is not configured. '
                        'Live translation does not require an account.',
                style: theme.textTheme.bodySmall,
              ),
            ),
          );
        }

        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: auth.isSignedIn
                ? Row(
                    children: <Widget>[
                      Expanded(
                        child: Text(
                          'Signed in as ${auth.email ?? auth.currentUser?.uid ?? ''}',
                          style: theme.textTheme.bodyMedium,
                        ),
                      ),
                      TextButton(
                        onPressed: () => auth.signOut(),
                        child: const Text('Sign out'),
                      ),
                    ],
                  )
                : Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      TextField(
                        controller: _email,
                        keyboardType: TextInputType.emailAddress,
                        autofillHints: const <String>[AutofillHints.email],
                        decoration: const InputDecoration(
                          labelText: 'Email',
                          border: OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _password,
                        obscureText: true,
                        autofillHints: const <String>[AutofillHints.password],
                        decoration: const InputDecoration(
                          labelText: 'Password',
                          border: OutlineInputBorder(),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: <Widget>[
                          FilledButton(
                            onPressed:
                                _busy ? null : () => _submit(auth, false),
                            child: const Text('Sign in'),
                          ),
                          const SizedBox(width: 12),
                          OutlinedButton(
                            onPressed: _busy ? null : () => _submit(auth, true),
                            child: const Text('Create account'),
                          ),
                        ],
                      ),
                      if (auth.error != null) ...<Widget>[
                        const SizedBox(height: 8),
                        Text(
                          auth.error!,
                          style: TextStyle(color: theme.colorScheme.error),
                        ),
                      ],
                    ],
                  ),
          ),
        );
      },
    );
  }
}
