import 'package:flutter/material.dart';

import '../services/translation_service.dart';

/// Start/stop, pause/resume, reset and TTS controls.
class ControlBar extends StatelessWidget {
  const ControlBar({super.key, required this.service});

  final TranslationService service;

  @override
  Widget build(BuildContext context) {
    final connected = service.isConnected;
    return Wrap(
      spacing: 12,
      runSpacing: 12,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: <Widget>[
        FilledButton.icon(
          onPressed: connected ? () => service.stop() : service.canStart ? () => service.start() : null,
          icon: Icon(connected ? Icons.stop : Icons.play_arrow),
          label: Text(connected ? 'Stop' : 'Start translating'),
        ),
        OutlinedButton.icon(
          onPressed: !connected
              ? null
              : service.isPaused
                  ? service.resume
                  : service.pause,
          icon: Icon(service.isPaused ? Icons.play_arrow : Icons.pause),
          label: Text(service.isPaused ? 'Resume' : 'Pause'),
        ),
        OutlinedButton.icon(
          onPressed: connected ? service.reset : null,
          icon: const Icon(Icons.restart_alt),
          label: const Text('Reset'),
        ),
        Tooltip(
          message: service.isTtsEnabled ? 'Turn spoken output off' : 'Speak translations aloud on device',
          child: FilterChip(
            label: const Text('Speak'),
            avatar: Icon(
              service.isTtsEnabled ? Icons.volume_up : Icons.volume_off,
              size: 18,
            ),
            selected: service.isTtsEnabled,
            onSelected: (value) => service.setTtsEnabled(value),
          ),
        ),
      ],
    );
  }
}
