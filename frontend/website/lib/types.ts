/**
 * Message and data shapes mirrored from documentation/API_CONTRACT.md (v1).
 * Keep these aligned with the backend and the mobile client.
 */

export type LanguageCode = "ASL" | "ISL";
export type LanguageMode = "auto" | LanguageCode;
export type SessionStatus = "active" | "paused" | "stopped";
export type ServiceStatus = "available" | "unavailable";
export type HealthStatus = "ok" | "degraded";

export type ServerErrorCode =
  | "model_unavailable"
  | "processing_unavailable"
  | "invalid_message"
  | (string & {});

export interface Session {
  session_id: string;
  language_mode: LanguageMode;
  status: SessionStatus;
  created_at: string;
  expires_at: string;
}

export interface Health {
  status: HealthStatus;
  version: string;
  timestamp: string;
  services: {
    database: ServiceStatus;
    camera_processing: ServiceStatus;
    asl_model: ServiceStatus;
    isl_model: ServiceStatus;
    language_identifier: ServiceStatus;
    translator: ServiceStatus;
  };
}

export interface RecognizerInfo {
  language: LanguageCode;
  status: ServiceStatus;
  architecture: string;
  checkpoint: string;
  vocabulary_size: number;
}

export interface ModelsInfo {
  language_identification: {
    status: ServiceStatus;
    architecture: string;
    checkpoint: string;
  };
  recognizers: RecognizerInfo[];
  translator: {
    status: ServiceStatus;
    architecture: string;
  };
}

export interface Settings {
  tts_enabled: boolean;
  tts_voice: string;
  save_history: boolean;
  show_confidence: boolean;
}

/** The contract does not fix an exact row shape; these are the used fields. */
export interface HistoryEntry {
  id: string;
  text: string;
  language: LanguageCode | null;
  confidence: number | null;
  created_at?: string;
  timestamp?: string;
  sequence?: number | null;
}

export interface CreateSessionRequest {
  language_mode?: LanguageMode;
  tts_enabled?: boolean;
}

/** Text-only history row; allowed only with explicit server-side consent. */
export interface HistoryCreateRequest {
  text: string;
  language: LanguageCode;
  confidence: number;
  session_id?: string;
}

/* -------------------------------------------------------------------------- */
/* WebSocket messages                                                         */
/* -------------------------------------------------------------------------- */

export interface StatusMessage {
  type: "status";
  status: SessionStatus;
  session_id: string;
  message?: string;
}

export interface TranslationMessage {
  type: "translation";
  text: string;
  language: LanguageCode;
  confidence: number;
  is_final: boolean;
  session_status: SessionStatus;
  sequence: number;
  timestamp: string;
}

export interface NoticeMessage {
  type: "notice";
  code: string;
  message: string;
  retryable: boolean;
}

export interface ErrorMessage {
  type: "error";
  code: ServerErrorCode;
  message: string;
  retryable: boolean;
}

export interface PongMessage {
  type: "pong";
}

export type ServerMessage =
  | StatusMessage
  | TranslationMessage
  | NoticeMessage
  | ErrorMessage
  | PongMessage;

export interface ConfigMessage {
  type: "config";
  fps: number;
  jpeg_quality: number;
  tts_enabled: boolean;
}

export interface FrameMessage {
  type: "frame";
  sequence: number;
  timestamp_ms: number;
  encoding: "jpeg";
  data: string;
}

export type ControlAction = "pause" | "resume" | "reset" | "stop";

export interface ControlMessage {
  type: "control";
  action: ControlAction;
}

export interface PingMessage {
  type: "ping";
}

export type ClientMessage = ConfigMessage | FrameMessage | ControlMessage | PingMessage;

/** Client-side settings that map onto the contract's config message. */
export interface ClientConfig {
  fps: number;
  jpeg_quality: number;
  tts_enabled: boolean;
  language_mode: LanguageMode;
}

/** View-model used by the translation UI; never seeded with demo text. */
export interface TranslationState {
  text: string;
  language: LanguageCode | null;
  confidence: number | null;
  isFinal: boolean;
  sequence: number | null;
  timestamp: string | null;
  sessionStatus: SessionStatus | null;
}
