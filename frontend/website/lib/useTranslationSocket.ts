"use client";

import * as React from "react";
import { ApiError, createSession, deleteSession, getSession } from "./api";
import type {
  ClientMessage,
  ErrorMessage,
  LanguageCode,
  NoticeMessage,
  ServerErrorCode,
  ServerMessage,
  Session,
  SessionStatus,
  TranslationState,
} from "./types";

export type ConnectionState =
  | "idle"
  | "connecting"
  | "connected"
  | "reconnecting"
  | "disconnected"
  | "error";

export type CameraState = "idle" | "requesting" | "live" | "error";

export interface LocalHistoryEntry {
  id: string;
  text: string;
  language: LanguageCode;
  confidence: number | null;
  recordedAt: string;
  sequence: number | null;
}

const EMPTY_TRANSLATION: TranslationState = {
  text: "",
  language: null,
  confidence: null,
  isFinal: false,
  sequence: null,
  timestamp: null,
  sessionStatus: null,
};

const DEFAULT_FPS = 10;
const DEFAULT_JPEG_QUALITY = 70;
const MAX_FRAME_WIDTH = 640;
const MAX_HISTORY = 50;
const PING_INTERVAL_MS = 20_000;
const INITIAL_BACKOFF_MS = 500;
const MAX_BACKOFF_MS = 15_000;

function makeErrorMessage(
  code: ServerErrorCode,
  message: string,
  retryable: boolean,
): ErrorMessage {
  return { type: "error", code, message, retryable };
}

function describeError(error: unknown, fallback: string): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return fallback;
}

function errorCodeFrom(error: unknown, fallback: ServerErrorCode): ServerErrorCode {
  if (error instanceof ApiError && error.code) return error.code;
  return fallback;
}

function resolveWsBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_WS_URL?.trim();
  const apiUrl = process.env.NEXT_PUBLIC_API_URL?.trim() || "http://localhost:8000";
  const source = configured || apiUrl.replace(/^http/, "ws");

  return source
    .replace(/^http:\/\//i, "ws://")
    .replace(/^https:\/\//i, "wss://")
    .replace(/\/+$/, "");
}

function makeId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function useTranslationSocket() {
  const [connectionState, setConnectionState] = React.useState<ConnectionState>("idle");
  const [cameraState, setCameraState] = React.useState<CameraState>("idle");
  const [cameraError, setCameraError] = React.useState<string | null>(null);
  const [session, setSession] = React.useState<Session | null>(null);
  const [sessionStatus, setSessionStatus] = React.useState<SessionStatus | null>(null);
  const [translation, setTranslation] = React.useState<TranslationState>(EMPTY_TRANSLATION);
  const [lastNotice, setLastNotice] = React.useState<NoticeMessage | null>(null);
  const [lastError, setLastError] = React.useState<ErrorMessage | null>(null);
  const [paused, setPaused] = React.useState(false);
  const [halted, setHalted] = React.useState(false);
  const [ttsEnabled, setTtsEnabledState] = React.useState(false);
  const [ttsSupported, setTtsSupported] = React.useState(false);
  const [history, setHistory] = React.useState<LocalHistoryEntry[]>([]);
  const [historyConsent, setHistoryConsentState] = React.useState(false);
  const [fps, setFpsState] = React.useState(DEFAULT_FPS);

  const videoRef = React.useRef<HTMLVideoElement | null>(null);
  const canvasRef = React.useRef<HTMLCanvasElement | null>(null);
  const streamRef = React.useRef<MediaStream | null>(null);
  const socketRef = React.useRef<WebSocket | null>(null);
  const sessionRef = React.useRef<Session | null>(null);
  const frameTimerRef = React.useRef<ReturnType<typeof setInterval> | null>(null);
  const pingTimerRef = React.useRef<ReturnType<typeof setInterval> | null>(null);
  const reconnectTimerRef = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const sequenceRef = React.useRef(0);
  const reconnectAttemptRef = React.useRef(0);
  const startedRef = React.useRef(false);
  const pausedRef = React.useRef(false);
  const haltedRef = React.useRef(false);
  const cameraLiveRef = React.useRef(false);
  const disposedRef = React.useRef(false);
  const lastPongRef = React.useRef<number | null>(null);
  const ttsSupportedRef = React.useRef(false);
  const historyConsentRef = React.useRef(false);
  const sessionStatusRef = React.useRef<SessionStatus | null>(null);
  const configRef = React.useRef({
    fps: DEFAULT_FPS,
    jpegQuality: DEFAULT_JPEG_QUALITY,
    ttsEnabled: false,
  });

  const connectRef = React.useRef<(sessionId: string) => void>(() => {});
  const reconnectRef = React.useRef<(sessionId: string) => void>(() => {});
  const createSessionRef = React.useRef<() => Promise<void>>(async () => {});

  const sendMessage = React.useCallback((message: ClientMessage) => {
    const socket = socketRef.current;
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    try {
      socket.send(JSON.stringify(message));
    } catch {
      // If sending fails, the close handler owns reconnection.
    }
  }, []);

  const stopFrameLoop = React.useCallback(() => {
    if (frameTimerRef.current !== null) {
      clearInterval(frameTimerRef.current);
      frameTimerRef.current = null;
    }
  }, []);

  const startFrameLoop = React.useCallback(() => {
    stopFrameLoop();
    const intervalMs = Math.max(50, Math.round(1000 / configRef.current.fps));

    frameTimerRef.current = setInterval(() => {
      const video = videoRef.current;
      const socket = socketRef.current;
      if (!video || !socket || socket.readyState !== WebSocket.OPEN) return;
      if (pausedRef.current || haltedRef.current || !cameraLiveRef.current) return;
      if (video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA) return;
      if (!video.videoWidth || !video.videoHeight) return;

      let canvas = canvasRef.current;
      if (!canvas) {
        canvas = document.createElement("canvas");
        canvasRef.current = canvas;
      }
      const scale = Math.min(1, MAX_FRAME_WIDTH / video.videoWidth);
      const width = Math.max(1, Math.round(video.videoWidth * scale));
      const height = Math.max(1, Math.round(video.videoHeight * scale));
      if (canvas.width !== width) canvas.width = width;
      if (canvas.height !== height) canvas.height = height;

      const context = canvas.getContext("2d");
      if (!context) return;
      context.drawImage(video, 0, 0, width, height);

      const dataUrl = canvas.toDataURL("image/jpeg", configRef.current.jpegQuality / 100);
      const commaIndex = dataUrl.indexOf(",");
      const data = commaIndex >= 0 ? dataUrl.slice(commaIndex + 1) : "";
      if (!data) return;

      sequenceRef.current += 1;
      sendMessage({
        type: "frame",
        sequence: sequenceRef.current,
        timestamp_ms: Date.now(),
        encoding: "jpeg",
        data,
      });
    }, intervalMs);
  }, [sendMessage, stopFrameLoop]);

  const speakText = React.useCallback((text: string) => {
    if (!ttsSupportedRef.current || !text.trim()) return;
    try {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "en-US";
      window.speechSynthesis.speak(utterance);
    } catch {
      setLastNotice({
        type: "notice",
        code: "tts_failed",
        message: "Speech playback could not be started.",
        retryable: false,
      });
    }
  }, []);

  const handleServerMessage = React.useCallback(
    (raw: string) => {
      let message: ServerMessage;
      try {
        message = JSON.parse(raw) as ServerMessage;
      } catch {
        setLastError(
          makeErrorMessage("invalid_message", "The server sent an unreadable response.", true),
        );
        return;
      }
      if (!message || typeof message !== "object" || typeof message.type !== "string") return;

      switch (message.type) {
        case "status": {
          sessionStatusRef.current = message.status;
          setSessionStatus(message.status);
          if (message.status === "stopped") {
            stopFrameLoop();
            setConnectionState("disconnected");
          }
          if (message.status === "paused") {
            pausedRef.current = true;
            setPaused(true);
            stopFrameLoop();
          }
          if (message.status === "active") {
            pausedRef.current = false;
            setPaused(false);
            if (
              !haltedRef.current &&
              cameraLiveRef.current &&
              socketRef.current?.readyState === WebSocket.OPEN
            ) {
              startFrameLoop();
            }
          }
          if (message.message) {
            setLastNotice({
              type: "notice",
              code: "status",
              message: message.message,
              retryable: true,
            });
          }
          break;
        }
        case "translation": {
          if (haltedRef.current) break;
          const confidence = Number.isFinite(message.confidence) ? message.confidence : null;
          setTranslation({
            text: message.text,
            language: message.language,
            confidence,
            isFinal: message.is_final,
            sequence: message.sequence,
            timestamp: message.timestamp,
            sessionStatus: message.session_status,
          });
          setLastError(null);
          setLastNotice(null);

          if (message.is_final && message.text.trim()) {
            if (historyConsentRef.current) {
              setHistory((previous) =>
                [
                  {
                    id: makeId(),
                    text: message.text,
                    language: message.language,
                    confidence,
                    recordedAt: new Date().toISOString(),
                    sequence: message.sequence,
                  },
                  ...previous,
                ].slice(0, MAX_HISTORY),
              );
            }
            if (configRef.current.ttsEnabled) speakText(message.text);
          }
          break;
        }
        case "notice":
          setLastNotice(message);
          break;
        case "error": {
          setLastError(message);
          const fatal =
            message.code === "model_unavailable" ||
            message.code === "processing_unavailable" ||
            (!message.retryable && message.code !== "invalid_message");
          if (fatal) {
            haltedRef.current = true;
            setHalted(true);
            stopFrameLoop();
            setConnectionState("error");
          }
          break;
        }
        case "pong":
          lastPongRef.current = Date.now();
          break;
        default:
          break;
      }
    },
    [speakText, startFrameLoop, stopFrameLoop],
  );

  const connectSocket = React.useCallback(
    (sessionId: string) => {
      if (disposedRef.current) return;
      const existing = socketRef.current;
      if (
        existing &&
        (existing.readyState === WebSocket.OPEN || existing.readyState === WebSocket.CONNECTING)
      ) {
        return;
      }

      const url = `${resolveWsBaseUrl()}/ws/v1/translate?session_id=${encodeURIComponent(sessionId)}`;
      let socket: WebSocket;
      try {
        socket = new WebSocket(url);
      } catch (error) {
        setConnectionState("error");
        setLastError(
          makeErrorMessage(
            "websocket_unavailable",
            describeError(error, "Could not open the translation socket."),
            true,
          ),
        );
        reconnectRef.current(sessionId);
        return;
      }

      socketRef.current = socket;
      setConnectionState(reconnectAttemptRef.current > 0 ? "reconnecting" : "connecting");

      socket.onopen = () => {
        if (disposedRef.current) {
          socket.close();
          return;
        }
        reconnectAttemptRef.current = 0;
        lastPongRef.current = Date.now();
        if (!haltedRef.current) setConnectionState("connected");

        sendMessage({
          type: "config",
          fps: configRef.current.fps,
          jpeg_quality: configRef.current.jpegQuality,
          tts_enabled: configRef.current.ttsEnabled,
        });
        if (!haltedRef.current && cameraLiveRef.current && !pausedRef.current) {
          startFrameLoop();
        }
        if (pingTimerRef.current !== null) clearInterval(pingTimerRef.current);
        pingTimerRef.current = setInterval(() => {
          sendMessage({ type: "ping" });
        }, PING_INTERVAL_MS);
      };

      socket.onmessage = (event) => {
        if (typeof event.data === "string") handleServerMessage(event.data);
      };

      socket.onerror = () => {
        // The close event drives reconnect so state is not updated twice.
      };

      socket.onclose = (event) => {
        if (socketRef.current === socket) socketRef.current = null;
        if (pingTimerRef.current !== null) {
          clearInterval(pingTimerRef.current);
          pingTimerRef.current = null;
        }
        stopFrameLoop();

        if (disposedRef.current) return;
        if (!startedRef.current || haltedRef.current) {
          setConnectionState((current) => (current === "error" ? current : "disconnected"));
          return;
        }
        if (event.wasClean && sessionStatusRef.current === "stopped") {
          setConnectionState("disconnected");
          return;
        }
        reconnectRef.current(sessionId);
      };
    },
    [handleServerMessage, sendMessage, startFrameLoop, stopFrameLoop],
  );

  const scheduleReconnect = React.useCallback((sessionId: string) => {
    if (disposedRef.current || !startedRef.current || haltedRef.current) return;
    if (reconnectTimerRef.current !== null) return;

    const attempt = reconnectAttemptRef.current;
    reconnectAttemptRef.current = attempt + 1;
    const delay = Math.min(MAX_BACKOFF_MS, INITIAL_BACKOFF_MS * 2 ** attempt);
    setConnectionState("reconnecting");

    reconnectTimerRef.current = setTimeout(() => {
      reconnectTimerRef.current = null;
      if (disposedRef.current || !startedRef.current || haltedRef.current) return;
      void getSession(sessionId)
        .then(() => connectRef.current(sessionId))
        .catch(() => createSessionRef.current());
    }, delay);
  }, []);

  const startCamera = React.useCallback(async (): Promise<boolean> => {
    setCameraError(null);
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setCameraState("error");
      setCameraError(
        "Camera access is not available in this browser. Use a supported browser on a secure (HTTPS or localhost) origin.",
      );
      return false;
    }

    setCameraState("requesting");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: {
          facingMode: "user",
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      });
      if (disposedRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return false;
      }

      streamRef.current = stream;
      const video = videoRef.current;
      if (video) {
        video.srcObject = stream;
        try {
          await video.play();
        } catch {
          // Muted, inline video normally plays; ignore autoplay restrictions.
        }
      }
      cameraLiveRef.current = true;
      setCameraState("live");
      return true;
    } catch (error) {
      let message = describeError(error, "Could not access the camera.");
      if (typeof DOMException !== "undefined" && error instanceof DOMException) {
        if (error.name === "NotAllowedError" || error.name === "PermissionDeniedError") {
          message =
            "Camera permission was denied. Allow camera access in your browser settings and try again.";
        } else if (error.name === "NotFoundError" || error.name === "DevicesNotFoundError") {
          message = "No camera was found on this device.";
        } else if (error.name === "NotReadableError") {
          message = "The camera is already in use by another application.";
        }
      }
      cameraLiveRef.current = false;
      setCameraState("error");
      setCameraError(message);
      return false;
    }
  }, []);

  const stopCamera = React.useCallback(() => {
    cameraLiveRef.current = false;
    stopFrameLoop();
    const stream = streamRef.current;
    streamRef.current = null;
    if (stream) stream.getTracks().forEach((track) => track.stop());
    const video = videoRef.current;
    if (video) video.srcObject = null;
    setCameraState("idle");
  }, [stopFrameLoop]);

  const createSessionAndConnect = React.useCallback(async () => {
    setConnectionState("connecting");
    setLastError(null);
    try {
      const created = await createSession({
        language_mode: "auto",
        tts_enabled: configRef.current.ttsEnabled,
      });
      if (disposedRef.current) {
        void deleteSession(created.session_id).catch(() => {});
        return;
      }
      sessionRef.current = created;
      setSession(created);
      sessionStatusRef.current = created.status;
      setSessionStatus(created.status);
      connectRef.current(created.session_id);
    } catch (error) {
      startedRef.current = false;
      setConnectionState("error");
      setLastError(
        makeErrorMessage(
          errorCodeFrom(error, "session_creation_failed"),
          describeError(error, "Could not create a translation session."),
          true,
        ),
      );
      stopCamera();
    }
  }, [stopCamera]);

  const cleanupConnection = React.useCallback(() => {
    const socket = socketRef.current;
    socketRef.current = null;
    if (socket) {
      socket.onopen = null;
      socket.onmessage = null;
      socket.onerror = null;
      socket.onclose = null;
      if (
        typeof WebSocket !== "undefined" &&
        (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)
      ) {
        try {
          socket.close(1000, "client cleanup");
        } catch {
          // Already closing.
        }
      }
    }
    if (reconnectTimerRef.current !== null) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
    if (pingTimerRef.current !== null) {
      clearInterval(pingTimerRef.current);
      pingTimerRef.current = null;
    }
    stopFrameLoop();
  }, [stopFrameLoop]);

  const cleanupAll = React.useCallback(() => {
    cleanupConnection();
    stopCamera();
    const id = sessionRef.current?.session_id;
    sessionRef.current = null;
    startedRef.current = false;
    haltedRef.current = false;
    pausedRef.current = false;
    if (id) void deleteSession(id).catch(() => {});
  }, [cleanupConnection, stopCamera]);

  // Refs let the socket callbacks call the latest controller without recreating
  // listeners or introducing circular hook dependencies.
  connectRef.current = connectSocket;
  reconnectRef.current = scheduleReconnect;
  createSessionRef.current = createSessionAndConnect;

  const start = React.useCallback(async () => {
    if (startedRef.current || cameraLiveRef.current) return;
    setLastError(null);
    setLastNotice(null);
    const cameraReady = await startCamera();
    if (!cameraReady || disposedRef.current) return;

    startedRef.current = true;
    haltedRef.current = false;
    pausedRef.current = false;
    setHalted(false);
    setPaused(false);
    reconnectAttemptRef.current = 0;
    sequenceRef.current = 0;
    setTranslation(EMPTY_TRANSLATION);
    await createSessionRef.current();
  }, [startCamera]);

  const stop = React.useCallback(async () => {
    if (!startedRef.current && !cameraLiveRef.current && sessionRef.current === null) return;
    startedRef.current = false;
    haltedRef.current = false;
    pausedRef.current = false;
    sendMessage({ type: "control", action: "stop" });

    const id = sessionRef.current?.session_id;
    cleanupConnection();
    stopCamera();
    sessionRef.current = null;
    sessionStatusRef.current = null;
    setSession(null);
    setSessionStatus(null);
    setConnectionState("disconnected");
    setTranslation(EMPTY_TRANSLATION);
    setLastNotice(null);
    setLastError(null);
    setHalted(false);
    setPaused(false);

    if (id) {
      try {
        await deleteSession(id);
      } catch {
        // Session cleanup is best effort.
      }
    }
  }, [cleanupConnection, sendMessage, stopCamera]);

  const retry = React.useCallback(async () => {
    if (disposedRef.current) return;
    if (!cameraLiveRef.current) {
      const cameraReady = await startCamera();
      if (!cameraReady || disposedRef.current) return;
    }

    const oldId = sessionRef.current?.session_id;
    haltedRef.current = false;
    pausedRef.current = false;
    setHalted(false);
    setPaused(false);
    setLastError(null);
    setConnectionState("reconnecting");
    cleanupConnection();
    if (oldId) void deleteSession(oldId).catch(() => {});
    sessionRef.current = null;
    setSession(null);
    await createSessionRef.current();
  }, [cleanupConnection, startCamera]);

  const pause = React.useCallback(() => {
    if (!startedRef.current || pausedRef.current) return;
    pausedRef.current = true;
    setPaused(true);
    stopFrameLoop();
    sendMessage({ type: "control", action: "pause" });
    setLastNotice({
      type: "notice",
      code: "paused",
      message: "Recognition paused. No frames are being sent.",
      retryable: false,
    });
  }, [sendMessage, stopFrameLoop]);

  const resume = React.useCallback(() => {
    if (!startedRef.current || !pausedRef.current) return;
    pausedRef.current = false;
    setPaused(false);
    setLastNotice(null);
    sendMessage({ type: "control", action: "resume" });
    if (
      !haltedRef.current &&
      cameraLiveRef.current &&
      socketRef.current?.readyState === WebSocket.OPEN
    ) {
      startFrameLoop();
    }
  }, [sendMessage, startFrameLoop]);

  const reset = React.useCallback(() => {
    sendMessage({ type: "control", action: "reset" });
    setTranslation(EMPTY_TRANSLATION);
    setLastNotice(null);
    if (!haltedRef.current) setLastError(null);
    if (
      !haltedRef.current &&
      cameraLiveRef.current &&
      !pausedRef.current &&
      socketRef.current?.readyState === WebSocket.OPEN
    ) {
      startFrameLoop();
    }
  }, [sendMessage, startFrameLoop]);

  const clear = React.useCallback(() => {
    setTranslation(EMPTY_TRANSLATION);
    setLastNotice(null);
  }, []);

  const copy = React.useCallback(async (): Promise<boolean> => {
    const text = translation.text.trim();
    if (!text) return false;
    if (typeof navigator === "undefined" || !navigator.clipboard?.writeText) {
      setLastError(
        makeErrorMessage(
          "clipboard_unavailable",
          "Clipboard access is not available. Select the text and copy it manually.",
          true,
        ),
      );
      return false;
    }
    try {
      await navigator.clipboard.writeText(text);
      setLastNotice({
        type: "notice",
        code: "copied",
        message: "Translation copied to clipboard.",
        retryable: false,
      });
      return true;
    } catch {
      setLastError(
        makeErrorMessage(
          "clipboard_unavailable",
          "Clipboard access was blocked. Select the text and copy it manually.",
          true,
        ),
      );
      return false;
    }
  }, [translation.text]);

  const setTtsEnabled = React.useCallback(
    (enabled: boolean) => {
      if (enabled && !ttsSupportedRef.current) {
        setLastNotice({
          type: "notice",
          code: "tts_unsupported",
          message: "Speech synthesis is not supported in this browser.",
          retryable: false,
        });
        return;
      }
      configRef.current.ttsEnabled = enabled;
      setTtsEnabledState(enabled);
      sendMessage({
        type: "config",
        fps: configRef.current.fps,
        jpeg_quality: configRef.current.jpegQuality,
        tts_enabled: enabled,
      });
    },
    [sendMessage],
  );

  const setFps = React.useCallback(
    (next: number) => {
      const clamped = Math.min(30, Math.max(1, Math.round(next)));
      configRef.current.fps = clamped;
      setFpsState(clamped);
      if (startedRef.current) {
        startFrameLoop();
        sendMessage({
          type: "config",
          fps: clamped,
          jpeg_quality: configRef.current.jpegQuality,
          tts_enabled: configRef.current.ttsEnabled,
        });
      }
    },
    [sendMessage, startFrameLoop],
  );

  const setHistoryConsent = React.useCallback((enabled: boolean) => {
    historyConsentRef.current = enabled;
    setHistoryConsentState(enabled);
  }, []);

  const clearHistory = React.useCallback(() => {
    setHistory([]);
  }, []);

  React.useEffect(() => {
    const supported =
      typeof window !== "undefined" &&
      "speechSynthesis" in window &&
      typeof SpeechSynthesisUtterance !== "undefined";
    ttsSupportedRef.current = supported;
    setTtsSupported(supported);
  }, []);

  React.useEffect(() => {
    disposedRef.current = false;
    return () => {
      disposedRef.current = true;
      cleanupAll();
    };
  }, [cleanupAll]);

  return {
    videoRef,
    connectionState,
    cameraState,
    cameraError,
    session,
    sessionStatus,
    translation,
    lastNotice,
    lastError,
    paused,
    isHalted: halted,
    ttsEnabled,
    ttsSupported,
    history,
    historyConsent,
    fps,
    hasTranslation: translation.text.trim().length > 0,
    start,
    stop,
    retry,
    pause,
    resume,
    reset,
    clear,
    copy,
    setTtsEnabled,
    setFps,
    setHistoryConsent,
    clearHistory,
  };
}

export type UseTranslationSocketResult = ReturnType<typeof useTranslationSocket>;
