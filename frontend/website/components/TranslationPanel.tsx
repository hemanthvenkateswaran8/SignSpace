"use client";

import type { ErrorMessage, NoticeMessage, TranslationState } from "@/lib/types";
import { ErrorBanner } from "./ErrorBanner";

export interface TranslationPanelProps {
  translation: TranslationState;
  notice: NoticeMessage | null;
  error: ErrorMessage | null;
  onCopy: () => void | Promise<void>;
  onRetry: () => void;
}

const statusLabels: Record<string, string> = {
  active: "Live",
  paused: "Paused",
  stopped: "Stopped",
};

export function TranslationPanel({
  translation,
  notice,
  error,
  onCopy,
  onRetry,
}: TranslationPanelProps) {
  const hasText = translation.text.trim().length > 0;
  const confidence =
    translation.confidence !== null && Number.isFinite(translation.confidence)
      ? `${Math.round(translation.confidence * 100)}%`
      : null;
  const statusLabel = translation.sessionStatus
    ? statusLabels[translation.sessionStatus] ?? translation.sessionStatus
    : "Idle";

  return (
    <section
      aria-labelledby="translation-heading"
      className="flex flex-col rounded-2xl border border-slate-800 bg-slate-900/60 p-4 shadow-panel sm:p-5"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 id="translation-heading" className="text-base font-semibold text-slate-100">
            Translation
          </h2>
          <p className="mt-1 text-xs text-slate-400">Recognized text appears here</p>
        </div>
        <span
          className="inline-flex w-fit items-center rounded-full border border-brand-400/30 bg-brand-500/10 px-3 py-1 text-xs font-semibold text-brand-200"
          aria-label="Detected language"
        >
          {translation.language ?? "Detecting…"}
        </span>
      </div>

      <div className="mt-4 flex flex-1 flex-col gap-3">
        <ErrorBanner error={error} onRetry={onRetry} />

        {notice && (
          <p
            role="status"
            className="rounded-xl border border-amber-400/30 bg-amber-400/10 px-4 py-2.5 text-sm text-amber-100"
          >
            {notice.message}
          </p>
        )}

        <div
          role="status"
          aria-live="polite"
          aria-atomic="true"
          aria-label="Recognized translation text"
          className="flex min-h-44 flex-1 flex-col rounded-2xl border border-slate-800 bg-slate-950/70 p-5"
        >
          {hasText ? (
            <>
              <p className="whitespace-pre-wrap text-2xl font-medium leading-relaxed text-slate-50">
                {translation.text}
              </p>
              <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 pt-5 text-xs text-slate-400">
                <span>Status: {statusLabel}</span>
                {confidence && <span>Confidence: {confidence}</span>}
                {translation.sequence !== null && <span>Frame #{translation.sequence}</span>}
              </div>
            </>
          ) : (
            <div className="flex flex-1 flex-col items-center justify-center gap-2 text-center">
              <p className="text-sm font-medium text-slate-300">No recognized text yet</p>
              <p className="mx-auto max-w-xs text-xs leading-relaxed text-slate-500">
                Start the camera to begin. Only text actually received from the server is shown —
                no sample or demo translations.
              </p>
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={() => void onCopy()}
          disabled={!hasText}
          className="inline-flex w-fit items-center justify-center rounded-lg border border-slate-700 bg-slate-800/60 px-3.5 py-2 text-sm font-semibold text-slate-200 transition-colors hover:bg-slate-700/60 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Copy translation
        </button>
      </div>
    </section>
  );
}
