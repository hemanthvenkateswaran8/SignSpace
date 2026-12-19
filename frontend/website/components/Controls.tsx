"use client";

import * as React from "react";
import type { LocalHistoryEntry } from "@/lib/useTranslationSocket";

export interface ControlsProps {
  canControl: boolean;
  canCopy: boolean;
  paused: boolean;
  ttsEnabled: boolean;
  ttsSupported: boolean;
  fps: number;
  history: LocalHistoryEntry[];
  historyConsent: boolean;
  onPause: () => void;
  onResume: () => void;
  onReset: () => void;
  onClear: () => void;
  onCopy: () => void | Promise<void>;
  onToggleTts: (enabled: boolean) => void;
  onFpsChange: (fps: number) => void;
  onToggleHistoryConsent: (enabled: boolean) => void;
  onClearHistory: () => void;
}

const actionButton =
  "inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-800/60 px-3.5 py-2 text-sm font-semibold text-slate-200 transition-colors hover:bg-slate-700/60 disabled:cursor-not-allowed disabled:opacity-40";
const toggleButton =
  "inline-flex items-center justify-center rounded-lg border px-3.5 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-40";

const FPS_OPTIONS = [5, 8, 10, 15];

function formatTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function Controls({
  canControl,
  canCopy,
  paused,
  ttsEnabled,
  ttsSupported,
  fps,
  history,
  historyConsent,
  onPause,
  onResume,
  onReset,
  onClear,
  onCopy,
  onToggleTts,
  onFpsChange,
  onToggleHistoryConsent,
  onClearHistory,
}: ControlsProps) {
  const [drawerOpen, setDrawerOpen] = React.useState(false);

  return (
    <section
      aria-labelledby="controls-heading"
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 shadow-panel sm:p-5"
    >
      <div>
        <h2 id="controls-heading" className="text-base font-semibold text-slate-100">
          Controls
        </h2>
        <p className="mt-1 text-xs text-slate-400">Pause, reset, and local session tools</p>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <button
          type="button"
          onClick={paused ? onResume : onPause}
          disabled={!canControl}
          className={actionButton}
        >
          {paused ? "Resume" : "Pause"}
        </button>
        <button type="button" onClick={onReset} disabled={!canControl} className={actionButton}>
          Reset
        </button>
        <button type="button" onClick={onClear} className={actionButton}>
          Clear text
        </button>
        <button type="button" onClick={() => void onCopy()} disabled={!canCopy} className={actionButton}>
          Copy
        </button>
        <button
          type="button"
          aria-pressed={ttsEnabled}
          disabled={!ttsSupported}
          onClick={() => onToggleTts(!ttsEnabled)}
          className={`${toggleButton} ${
            ttsEnabled
              ? "border-brand-400/50 bg-brand-500/15 text-brand-100"
              : "border-slate-700 bg-slate-800/60 text-slate-200"
          }`}
        >
          TTS: {ttsEnabled ? "on" : "off"}
        </button>

        <label className="ml-auto inline-flex items-center gap-2 text-xs font-medium text-slate-300">
          Frame rate
          <select
            value={fps}
            disabled={!canControl}
            onChange={(event) => onFpsChange(Number(event.target.value))}
            className="rounded-lg border border-slate-700 bg-slate-800 px-2 py-1.5 text-sm text-slate-100 disabled:cursor-not-allowed disabled:opacity-40"
            aria-label="Camera frame rate in frames per second"
          >
            {FPS_OPTIONS.map((option) => (
              <option key={option} value={option}>
                {option} fps
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          onClick={() => setDrawerOpen((open) => !open)}
          aria-expanded={drawerOpen}
          aria-controls="history-drawer"
          className={actionButton}
        >
          History ({history.length})
        </button>
      </div>

      {!ttsSupported && (
        <p className="mt-2 text-xs text-amber-300">
          Speech synthesis is not available in this browser; TTS stays off.
        </p>
      )}

      <div
        id="history-drawer"
        hidden={!drawerOpen}
        className="mt-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
      >
        <label className="flex cursor-pointer items-start gap-3 text-sm text-slate-300">
          <input
            type="checkbox"
            checked={historyConsent}
            onChange={(event) => onToggleHistoryConsent(event.target.checked)}
            className="mt-1 h-4 w-4 shrink-0 accent-brand-500"
          />
          <span>
            Keep a session-only history of recognized phrases. Stored in this browser tab only,
            text only, no video, and never sent to the server.
          </span>
        </label>

        {history.length === 0 ? (
          <p className="mt-3 text-xs leading-relaxed text-slate-500">
            History is empty. Entries appear here only after you enable consent and the server
            returns a final translation.
          </p>
        ) : (
          <ol className="mt-3 space-y-2">
            {history.map((entry) => (
              <li
                key={entry.id}
                className="rounded-lg border border-slate-800 bg-slate-900/70 px-3 py-2 text-sm"
              >
                <p className="text-slate-100">{entry.text}</p>
                <p className="mt-1 text-xs text-slate-500">
                  {entry.language}
                  {entry.confidence !== null ? ` · ${Math.round(entry.confidence * 100)}%` : ""}
                  {entry.sequence !== null ? ` · frame #${entry.sequence}` : ""}
                  {formatTime(entry.recordedAt) ? ` · ${formatTime(entry.recordedAt)}` : ""}
                </p>
              </li>
            ))}
          </ol>
        )}

        <button
          type="button"
          onClick={onClearHistory}
          disabled={history.length === 0}
          className="mt-3 inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-1.5 text-xs font-semibold text-slate-300 transition-colors hover:bg-slate-700/60 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Clear history
        </button>
      </div>
    </section>
  );
}
