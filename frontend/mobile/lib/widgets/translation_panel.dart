import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../services/translation_service.dart';
import 'language_badge.dart';

/// Displays verified server translations plus in-memory session-only history.
class TranslationPanel extends StatelessWidget {
  const TranslationPanel({super.key, required this.service});

  final TranslationService service;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;
    final latest = service.latestTranslation;
    final hasResult = latest != null && latest.hasText;
    final history = service.sessionHistory.reversed.toList();

    return Card(
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: <Widget>[
            Row(
              children: <Widget>[
                Icon(Icons.translate, color: colors.primary),
                const SizedBox(width: 8),
                Expanded(
                  child: Text('Translation', style: textTheme.titleMedium),
                ),
                LanguageBadge(language: latest?.language),
                IconButton(
                  tooltip: service.showConfidence ? 'Hide confidence' : 'Show confidence',
                  icon: Icon(
                    service.showConfidence ? Icons.visibility : Icons.visibility_off,
                  ),
                  onPressed: () => service.setShowConfidence(!service.showConfidence),
                ),
              ],
            ),
            const SizedBox(height: 12),
            AnimatedSwitcher(
              duration: const Duration(milliseconds: 200),
              child: hasResult
                  ? _ResultView(
                      key: ValueKey<String>(latest.text),
                      text: latest.text,
                      confidence: latest.confidence,
                      showConfidence: service.showConfidence,
                      onCopy: () => _copy(context, latest.text),
                    )
                  : _EmptyResult(key: const ValueKey<String>('empty')),
            ),
            const Divider(height: 32),
            Row(
              children: <Widget>[
                Text(
                  'Session history (${history.length})',
                  style: textTheme.titleSmall,
                ),
                const Spacer(),
                TextButton.icon(
                  onPressed: history.isEmpty ? null : service.clearHistory,
                  icon: const Icon(Icons.delete_outline),
                  label: const Text('Clear'),
                ),
              ],
            ),
            if (history.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 16),
                child: Text(
                  'No entries yet. History is text-only and stays in memory for this session.',
                  style: textTheme.bodyMedium?.copyWith(color: colors.onSurfaceVariant),
                ),
              )
            else
              ListView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: history.length,
                itemBuilder: (context, index) {
                  final item = history[index];
                  return ListTile(
                    dense: true,
                    leading: LanguageBadge(language: item.language, compact: true),
                    title: Text(item.text),
                    subtitle: service.showConfidence && item.confidence != null
                        ? Text('Confidence ${(item.confidence! * 100).round()}%')
                        : null,
                    trailing: Text(
                      MaterialLocalizations.of(context)
                          .formatTimeOfDay(TimeOfDay.fromDateTime(item.receivedAt)),
                      style: textTheme.bodySmall,
                    ),
                  );
                },
              ),
          ],
        ),
      ),
    );
  }

  void _copy(BuildContext context, String text) {
    Clipboard.setData(ClipboardData(text: text));
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Translation copied to clipboard')),
    );
  }
}

class _ResultView extends StatelessWidget {
  const _ResultView({
    super.key,
    required this.text,
    required this.confidence,
    required this.showConfidence,
    required this.onCopy,
  });

  final String text;
  final double? confidence;
  final bool showConfidence;
  final VoidCallback onCopy;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final theme = Theme.of(context);
    final value = (confidence ?? 0).clamp(0.0, 1.0).toDouble();

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colors.primaryContainer,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          SelectableText(
            text,
            style: theme.textTheme.headlineSmall?.copyWith(
              color: colors.onPrimaryContainer,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 12),
          Row(
            children: <Widget>[
              if (showConfidence && confidence != null) ...<Widget>[
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(
                        'Confidence ${(value * 100).round()}%',
                        style: theme.textTheme.labelMedium?.copyWith(
                          color: colors.onPrimaryContainer,
                        ),
                      ),
                      const SizedBox(height: 6),
                      LinearProgressIndicator(
                        value: value,
                        minHeight: 6,
                        color: colors.primary,
                        backgroundColor: colors.onPrimaryContainer.withOpacity(0.2),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
              ],
              IconButton.filledTonal(
                tooltip: 'Copy translation',
                icon: const Icon(Icons.copy),
                onPressed: onCopy,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _EmptyResult extends StatelessWidget {
  const _EmptyResult({super.key});

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        border: Border.all(color: colors.outline),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        children: <Widget>[
          Icon(Icons.translate, size: 36, color: colors.onSurfaceVariant),
          const SizedBox(height: 10),
          Text(
            'No translation yet',
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 6),
          Text(
            'A result appears only when the backend returns a verified recognition. Nothing is guessed.',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  color: colors.onSurfaceVariant,
                ),
          ),
        ],
      ),
    );
  }
}
