import 'package:flutter/material.dart';

import '../models/translation_event.dart';

/// Read-only badge showing the language detected by the backend.
///
/// There is deliberately no manual language picker in the normal flow.
class LanguageBadge extends StatelessWidget {
  const LanguageBadge({super.key, this.language, this.compact = false});

  final SignLanguage? language;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final label = language?.wireName ?? 'AUTO';
    final semanticsLabel = language == null
        ? 'Sign language is being detected automatically'
        : 'Detected sign language: ${language!.displayName}';

    return Semantics(
      label: semanticsLabel,
      child: Container(
        padding: EdgeInsets.symmetric(
          horizontal: compact ? 8 : 12,
          vertical: compact ? 4 : 6,
        ),
        decoration: BoxDecoration(
          color: colors.primaryContainer,
          borderRadius: BorderRadius.circular(999),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: <Widget>[
            Icon(
              Icons.translate,
              size: compact ? 14 : 16,
              color: colors.onPrimaryContainer,
            ),
            SizedBox(width: compact ? 4 : 6),
            Text(
              label,
              style: (compact ? Theme.of(context).textTheme.labelSmall : Theme.of(context).textTheme.labelLarge)
                  ?.copyWith(
                    color: colors.onPrimaryContainer,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.6,
                  ),
            ),
          ],
        ),
      ),
    );
  }
}
