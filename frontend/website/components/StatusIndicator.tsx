import type { SessionStatus } from "@/lib/types";
import type { CameraState, ConnectionState } from "@/lib/useTranslationSocket";

export interface StatusIndicatorProps {
  connection: ConnectionState;
  camera: CameraState;
  paused: boolean;
  sessionStatus: SessionStatus | null;
}

type Tone = "good" | "warn" | "bad" | "idle";

const connectionLabels: Record<ConnectionState, string> = {
  idle: "Not connected",
  connecting: "Connecting",
  connected: "Connected",
  reconnecting: "Reconnecting",
  disconnected: "Disconnected",
  error: "Error",
};

const cameraLabels: Record<CameraState, string> = {
  idle: "Camera off",
  requesting: "Requesting camera",
  live: "Camera live",
  error: "Camera error",
};

const sessionLabels: Record<SessionStatus | "idle", string> = {
  active: "Session active",
  paused: "Session paused",
  stopped: "Session stopped",
  idle: "No session",
};

const toneClasses: Record<Tone, string> = {
  good: "border-emerald-400/30 bg-emerald-400/10 text-emerald-200",
  warn: "border-amber-400/30 bg-amber-400/10 text-amber-200",
  bad: "border-rose-400/30 bg-rose-400/10 text-rose-200",
  idle: "border-slate-700 bg-slate-800/50 text-slate-400",
};

const dotClasses: Record<Tone, string> = {
  good: "bg-emerald-400",
  warn: "bg-amber-400",
  bad: "bg-rose-400",
  idle: "bg-slate-500",
};

function Badge({ label, tone }: { label: string; tone: Tone }) {
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${toneClasses[tone]}`}
    >
      <span aria-hidden="true" className={`h-1.5 w-1.5 rounded-full ${dotClasses[tone]}`} />
      {label}
    </span>
  );
}

function connectionTone(state: ConnectionState): Tone {
  if (state === "connected") return "good";
  if (state === "connecting" || state === "reconnecting") return "warn";
  if (state === "error") return "bad";
  return "idle";
}

function cameraTone(state: CameraState): Tone {
  if (state === "live") return "good";
  if (state === "requesting") return "warn";
  if (state === "error") return "bad";
  return "idle";
}

function sessionTone(status: SessionStatus | null): Tone {
  if (status === "active") return "good";
  if (status === "paused") return "warn";
  if (status === "stopped") return "idle";
  return "idle";
}

export function StatusIndicator({
  connection,
  camera,
  paused,
  sessionStatus,
}: StatusIndicatorProps) {
  return (
    <div className="flex flex-wrap items-center gap-2" aria-label="SignSpace status">
      <Badge label={`Connection: ${connectionLabels[connection]}`} tone={connectionTone(connection)} />
      <Badge label={cameraLabels[camera]} tone={cameraTone(camera)} />
      <Badge
        label={sessionLabels[sessionStatus ?? "idle"]}
        tone={sessionTone(sessionStatus)}
      />
      {paused && <Badge label="Recognition paused" tone="warn" />}
    </div>
  );
}
