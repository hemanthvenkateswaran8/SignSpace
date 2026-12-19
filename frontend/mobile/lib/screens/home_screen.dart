import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/auth_service.dart';
import '../services/translation_service.dart';
import '../widgets/auth_panel.dart';
import '../widgets/camera_preview.dart';
import '../widgets/control_bar.dart';
import '../widgets/status_banner.dart';
import '../widgets/translation_panel.dart';

/// Main SignSpace screen: responsive two-column layout on wide displays.
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final auth = context.read<AuthService>();
      auth.onTokenChanged = (token) {
        if (mounted) context.read<TranslationService>().setAuthToken(token);
      };
      unawaited(auth.initialize());
      unawaited(context.read<TranslationService>().initialize());
    });
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<TranslationService>(
      builder: (context, service, _) {
        final colors = Theme.of(context).colorScheme;
        final textTheme = Theme.of(context).textTheme;

        return Scaffold(
          appBar: AppBar(
            title: Row(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                Icon(Icons.translate, color: colors.primary),
                const SizedBox(width: 10),
                const Text('SignSpace'),
              ],
            ),
            actions: <Widget>[
              Semantics(
                label: 'Connection status: ${_connectionLabel(service)}',
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: <Widget>[
                      Icon(_connectionIcon(service), size: 16, color: colors.primary),
                      const SizedBox(width: 6),
                      Text(_connectionLabel(service), style: textTheme.labelMedium),
                    ],
                  ),
                ),
              ),
            ],
          ),
          body: SafeArea(
            child: LayoutBuilder(
              builder: (context, constraints) {
                final isWide = constraints.maxWidth >= 900;
                return SingleChildScrollView(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: <Widget>[
                      _BrandHeader(textTheme: textTheme, colors: colors),
                      const SizedBox(height: 16),
                      const AuthPanel(),
                      const SizedBox(height: 16),
                      StatusBanner(service: service),
                      const SizedBox(height: 16),
                      if (isWide)
                        Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: <Widget>[
                            Expanded(
                              flex: 3,
                              child: CameraPreviewCard(service: service),
                            ),
                            const SizedBox(width: 16),
                            Expanded(
                              flex: 2,
                              child: TranslationPanel(service: service),
                            ),
                          ],
                        )
                      else
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: <Widget>[
                            CameraPreviewCard(service: service),
                            const SizedBox(height: 16),
                            TranslationPanel(service: service),
                          ],
                        ),
                      const SizedBox(height: 16),
                      ControlBar(service: service),
                      const SizedBox(height: 16),
                      Text(
                        'Sign language is detected automatically from motion over time. '
                        'Camera frames stay in memory and history is text-only for this session.',
                        style: textTheme.bodySmall?.copyWith(color: colors.onSurfaceVariant),
                      ),
                    ],
                  ),
                );
              },
            ),
          ),
        );
      },
    );
  }

  String _connectionLabel(TranslationService service) {
    switch (service.connectionState) {
      case TranslationConnectionState.connected:
        return service.isPaused ? 'Paused' : 'Live';
      case TranslationConnectionState.connecting:
      case TranslationConnectionState.starting:
        return 'Starting';
      case TranslationConnectionState.reconnecting:
        return 'Reconnecting';
      case TranslationConnectionState.failed:
        return 'Error';
      case TranslationConnectionState.stopped:
      case TranslationConnectionState.idle:
        return 'Idle';
    }
  }

  IconData _connectionIcon(TranslationService service) {
    switch (service.connectionState) {
      case TranslationConnectionState.connected:
        return service.isPaused ? Icons.pause_circle : Icons.cloud_done;
      case TranslationConnectionState.connecting:
      case TranslationConnectionState.starting:
      case TranslationConnectionState.reconnecting:
        return Icons.sync;
      case TranslationConnectionState.failed:
        return Icons.error_outline;
      case TranslationConnectionState.stopped:
      case TranslationConnectionState.idle:
        return Icons.cloud_off;
    }
  }
}

class _BrandHeader extends StatelessWidget {
  const _BrandHeader({required this.textTheme, required this.colors});

  final TextTheme textTheme;
  final ColorScheme colors;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: <Widget>[
        Text(
          'Breaking Communication Barriers',
          style: textTheme.headlineSmall?.copyWith(
            color: colors.primary,
            fontWeight: FontWeight.w700,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          'Real-time sign-language translation. Tap Start translating when you are ready.',
          style: textTheme.bodyMedium,
        ),
      ],
    );
  }
}
