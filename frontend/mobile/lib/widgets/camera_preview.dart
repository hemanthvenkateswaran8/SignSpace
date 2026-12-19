import 'package:camera/camera.dart';
import 'package:flutter/material.dart';

import '../services/translation_service.dart';

/// Camera surface with explicit initializing / denied / unavailable states.
class CameraPreviewCard extends StatelessWidget {
  const CameraPreviewCard({super.key, required this.service});

  final TranslationService service;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return Card(
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: <Widget>[
            Row(
              children: <Widget>[
                Icon(Icons.videocam, color: colors.primary),
                const SizedBox(width: 8),
                Text('Live camera', style: textTheme.titleMedium),
                const Spacer(),
                LanguageChip(service: service),
              ],
            ),
            const SizedBox(height: 12),
            Semantics(
              container: true,
              label: 'Camera preview. ${_semanticLabel()}',
              child: _buildBody(context),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildBody(BuildContext context) {
    final controller = service.cameraController;
    if (service.cameraState == CameraState.ready && controller != null) {
      return AspectRatio(
        aspectRatio: controller.value.aspectRatio,
        child: Stack(
          fit: StackFit.expand,
          children: <Widget>[
            ClipRRect(
              borderRadius: BorderRadius.circular(14),
              child: CameraPreview(controller),
            ),
            const Positioned(
              top: 10,
              left: 10,
              child: _LiveChip(),
            ),
          ],
        ),
      );
    }
    return AspectRatio(
      aspectRatio: 4 / 3,
      child: Container(
        decoration: BoxDecoration(
          color: Theme.of(context).colorScheme.surface,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(color: Theme.of(context).colorScheme.outline),
        ),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: <Widget>[
              Icon(_placeholderIcon(), size: 44, color: Theme.of(context).colorScheme.primary),
              const SizedBox(height: 12),
              Text(
                _placeholderTitle(),
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.titleMedium,
              ),
              if (_placeholderMessage() != null) ...<Widget>[
                const SizedBox(height: 8),
                Text(
                  _placeholderMessage()!,
                  textAlign: TextAlign.center,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
              if (service.cameraState == CameraState.initializing) ...<Widget>[
                const SizedBox(height: 20),
                const CircularProgressIndicator(),
              ],
            ],
          ),
        ),
      ),
    );
  }

  IconData _placeholderIcon() {
    switch (service.cameraState) {
      case CameraState.initializing:
        return Icons.hourglass_empty;
      case CameraState.denied:
        return Icons.no_photography;
      case CameraState.unavailable:
        return Icons.videocam_off;
      case CameraState.ready:
      case CameraState.unknown:
        return Icons.videocam;
    }
  }

  String _placeholderTitle() {
    switch (service.cameraState) {
      case CameraState.initializing:
        return 'Initializing camera…';
      case CameraState.denied:
        return 'Camera permission denied';
      case CameraState.unavailable:
        return 'Camera unavailable';
      case CameraState.ready:
      case CameraState.unknown:
        return 'Camera is not active yet';
    }
  }

  String? _placeholderMessage() {
    switch (service.cameraState) {
      case CameraState.denied:
        return service.cameraMessage;
      case CameraState.unavailable:
        return service.cameraMessage ?? service.backendMessage;
      case CameraState.unknown:
        return 'Check the banner above, then tap Start.';
      case CameraState.initializing:
      case CameraState.ready:
        return null;
    }
  }

  String _semanticLabel() {
    if (service.cameraState == CameraState.ready) return 'Live video is active.';
    return _placeholderTitle();
  }
}

class _LiveChip extends StatelessWidget {
  const _LiveChip();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: Colors.black54,
        borderRadius: BorderRadius.circular(999),
      ),
      child: const Row(
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          Icon(Icons.circle, color: Colors.redAccent, size: 10),
          SizedBox(width: 6),
          Text(
            'LIVE',
            style: TextStyle(color: Colors.white, fontSize: 11, letterSpacing: 1),
          ),
        ],
      ),
    );
  }
}

/// Small non-interactive status label above the preview.
class LanguageChip extends StatelessWidget {
  const LanguageChip({super.key, required this.service});

  final TranslationService service;

  @override
  Widget build(BuildContext context) {
    final label = service.isPaused ? 'PAUSED' : 'AUTO MODE';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.tertiaryContainer,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        label,
        style: Theme.of(context).textTheme.labelSmall?.copyWith(
              color: Theme.of(context).colorScheme.onTertiaryContainer,
              fontWeight: FontWeight.w700,
            ),
      ),
    );
  }
}
