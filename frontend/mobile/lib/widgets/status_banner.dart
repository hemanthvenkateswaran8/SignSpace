import 'package:flutter/material.dart';

import '../services/translation_service.dart';

/// Surfaces honest backend, model, permission and notice states.
class StatusBanner extends StatelessWidget {
  const StatusBanner({super.key, required this.service});

  final TranslationService service;

  @override
  Widget build(BuildContext context) {
    final banner = _resolve(context);
    if (banner == null) return const SizedBox.shrink();

    final textTheme = Theme.of(context).textTheme;
    return Semantics(
      container: true,
      label: '${banner.title}. ${banner.message}',
      child: Container(
        width: double.infinity,
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: banner.background,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: Theme.of(context).colorScheme.outline),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Icon(banner.icon, color: banner.foreground, size: 24),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Text(
                    banner.title,
                    style: textTheme.titleMedium?.copyWith(
                      color: banner.foreground,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    banner.message,
                    style: textTheme.bodyMedium?.copyWith(color: banner.foreground),
                  ),
                  if (banner.retry != null) ...<Widget>[
                    const SizedBox(height: 4),
                    Align(
                      alignment: Alignment.centerLeft,
                      child: TextButton.icon(
                        onPressed: banner.retry,
                        icon: const Icon(Icons.refresh),
                        label: const Text('Retry'),
                        style: TextButton.styleFrom(foregroundColor: banner.foreground),
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  _Banner? _resolve(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final error = _BannerStyle(colors.errorContainer, colors.onErrorContainer);
    final info = _BannerStyle(colors.secondaryContainer, colors.onSecondaryContainer);

    if (service.cameraState == CameraState.denied) {
      return _Banner(
        title: 'Camera permission denied',
        message: service.cameraMessage ??
            'Enable camera access in your device settings, then tap Retry.',
        icon: Icons.no_photography,
        style: error,
        retry: () => service.retry(),
      );
    }
    if (service.backendUnavailable) {
      return _Banner(
        title: 'Backend unavailable',
        message: service.backendMessage ??
            'The translation service cannot be reached. Check your connection and try again.',
        icon: Icons.cloud_off,
        style: error,
        retry: () => service.retry(),
      );
    }
    if (service.modelUnavailable) {
      return _Banner(
        title: 'Model unavailable',
        message: service.modelMessage ??
            'No verified sign-recognition model is loaded. No translations will be invented.',
        icon: Icons.psychology,
        style: error,
        retry: () => service.retry(),
      );
    }
    if (service.insufficientInput) {
      return _Banner(
        title: 'Keep signing',
        message: service.notice?.message ??
            'Keep signing so the language can be identified.',
        icon: Icons.info_outline,
        style: info,
      );
    }
    if (service.isBusy) {
      return _Banner(
        title: 'Connecting',
        message: service.connectionMessage ??
            'Starting a secure translation session and the camera…',
        icon: Icons.sync,
        style: info,
      );
    }
    if (service.isPaused) {
      return _Banner(
        title: 'Translation paused',
        message: 'Frames are not being sent. Tap Resume to continue.',
        icon: Icons.pause_circle_outline,
        style: info,
      );
    }
    if (service.lastErrorMessage != null) {
      return _Banner(
        title: 'Attention',
        message: service.lastErrorMessage!,
        icon: Icons.info_outline,
        style: info,
      );
    }
    return null;
  }
}

class _BannerStyle {
  const _BannerStyle(this.background, this.foreground);

  final Color background;
  final Color foreground;
}

class _Banner {
  const _Banner({
    required this.title,
    required this.message,
    required this.icon,
    required this.style,
    this.retry,
  });

  final String title;
  final String message;
  final IconData icon;
  final _BannerStyle style;
  final VoidCallback? retry;

  Color get background => style.background;
  Color get foreground => style.foreground;
}
