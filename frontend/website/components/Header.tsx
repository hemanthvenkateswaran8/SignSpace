import type { SessionStatus } from "@/lib/types";
import type { CameraState, ConnectionState } from "@/lib/useTranslationSocket";
import { Brand } from "./Brand";
import { StatusIndicator } from "./StatusIndicator";

export interface HeaderProps {
  connection: ConnectionState;
  camera: CameraState;
  paused: boolean;
  sessionStatus: SessionStatus | null;
}

export function Header({ connection, camera, paused, sessionStatus }: HeaderProps) {
  return (
    <header className="border-b border-slate-800/80 bg-slate-950/70 backdrop-blur">
      <div className="mx-auto flex w-full max-w-6xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <Brand />
        <StatusIndicator
          connection={connection}
          camera={camera}
          paused={paused}
          sessionStatus={sessionStatus}
        />
      </div>
    </header>
  );
}
