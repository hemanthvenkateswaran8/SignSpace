"use client";

import * as React from "react";
import type { CameraState } from "@/lib/useTranslationSocket";

export interface CameraPanelProps {
  videoRef: React.RefObject<HTMLVideoElement | null>;
  cameraState: CameraState;
  cameraError: string | null;
  fps: number;
  isPaused: boolean;
  onStart: () => void | Promise<void>;
  onStop: () => void | Promise<void>;
}

const primaryButton =
  "inline-flex items-center justify-center rounded-lg bg-brand-500 px-3.5 py-2 text-sm font-semibold text-slate-950 transition-colors hover:bg-brand-400 disabled:cursor-not-allowed disabled:opacity-40";
const secondaryButton =
  "inline-flex items-center justify-center rounded-lg border border-slate-700 bg-slate-800/60 px-3.5 py-2 text-sm font-semibold text-slate-200 transition-colors hover:bg-slate-700/60 disabled:cursor-not-allowed disabled:opacity-40";

export function CameraPanel({
  videoRef,
  cameraState,
  cameraError,
  fps,
  isPaused,
  onStart,
  onStop,
}: CameraPanelProps) {
  const isLive = cameraState === "live";

  return (
    <section
      aria-labelledby="camera-heading"
      className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4 shadow-panel sm:p-5"
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 id="camera-heading" className="text-base font-semibold text-slate-100">
            Camera
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Mirrored preview · capturing at {fps} fps
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void onStart()}
            disabled={isLive || cameraState === "requesting"}
            className={primaryButton}
          >
            {cameraState === "requesting" ? "Starting…" : "Start camera"}
          </button>
          <button
            type="button"
            onClick={() => void onStop()}
            disabled={cameraState === "idle"}
            className={secondaryButton}
          >
            Stop camera
          </button>
        </div>
      </div>

      <div className="relative mt-4 aspect-video overflow-hidden rounded-2xl border border-slate-800 bg-slate-950">
        <video
          ref={videoRef}
          muted
          playsInline
          autoPlay
          aria-label="Mirrored camera preview"
          className={`h-full w-full scale-x-[-1] object-cover transition-opacity ${
            isLive ? "opacity-100" : "opacity-0"
          }`}
        />

        {!isLive && (
          <div className="absolute inset-0 grid place-items-center px-6 text-center">
            {cameraState === "requesting" ? (
              <p className="max-w-xs text-sm text-slate-300">Requesting camera permission…</p>
            ) : cameraState === "error" ? (
              <p role="alert" className="max-w-sm text-sm leading-relaxed text-rose-200">
                {cameraError}
              </p>
            ) : (
              <p className="max-w-xs text-sm leading-relaxed text-slate-400">
                Start the camera to show a mirrored preview.
              </p>
            )}
          </div>
        )}

        {isLive && isPaused && (
          <div className="absolute inset-x-0 bottom-0 bg-slate-950/80 px-4 py-2 text-center text-xs font-medium text-amber-200">
            Recognition paused — frames are not being sent
          </div>
        )}
      </div>

      <p className="mt-3 text-xs leading-relaxed text-slate-500">
        Frames are captured as JPEG at roughly {fps} fps and processed in memory. The preview is
        mirrored for you; the frames sent to the server are not mirrored. No video is stored.
      </p>
    </section>
  );
}
