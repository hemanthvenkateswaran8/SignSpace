import type {
  CreateSessionRequest,
  Health,
  HistoryCreateRequest,
  HistoryEntry,
  ModelsInfo,
  Session,
  Settings,
} from "./types";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export const API_V1_URL = `${API_BASE_URL}/api/v1`;

export class ApiError extends Error {
  readonly status: number;
  readonly code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
}

interface ErrorPayload {
  message?: string;
  code?: string;
}

function readErrorPayload(payload: unknown): ErrorPayload {
  if (typeof payload !== "object" || payload === null) return {};
  const record = payload as Record<string, unknown>;
  const detail = record.detail;
  let message: string | undefined;

  if (typeof detail === "string") {
    message = detail;
  } else if (Array.isArray(detail)) {
    const first = detail[0] as Record<string, unknown> | undefined;
    if (first && typeof first.msg === "string") message = first.msg;
  }
  if (!message && typeof record.message === "string") message = record.message;

  const code = typeof record.code === "string" ? record.code : undefined;
  return { message, code };
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, headers = {} } = options;
  let response: Response;

  try {
    response = await fetch(`${API_V1_URL}${path}`, {
      method,
      headers: {
        Accept: "application/json",
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...headers,
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      "Unable to reach the SignSpace server. Check your connection and try again.",
      0,
      "network_error",
    );
  }

  if (!response.ok) {
    let payload: ErrorPayload = {};
    try {
      payload = readErrorPayload(await response.json());
    } catch {
      // Non-JSON error body; fall back to the status text below.
    }
    throw new ApiError(
      payload.message || `Request failed with status ${response.status}.`,
      response.status,
      payload.code,
    );
  }

  if (response.status === 204) return undefined as T;

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(
      "The server returned an unreadable response.",
      response.status,
      "invalid_response",
    );
  }
}

function authHeaders(token: string): Record<string, string> {
  return { Authorization: `Bearer ${token}` };
}

function normalizeHistory(payload: unknown): HistoryEntry[] {
  if (Array.isArray(payload)) return payload as HistoryEntry[];
  if (
    typeof payload === "object" &&
    payload !== null &&
    Array.isArray((payload as { items?: unknown }).items)
  ) {
    return (payload as { items: HistoryEntry[] }).items;
  }
  return [];
}

export function createSession(requestBody: CreateSessionRequest = {}): Promise<Session> {
  return request<Session>("/sessions", {
    method: "POST",
    body: {
      language_mode: requestBody.language_mode ?? "auto",
      tts_enabled: requestBody.tts_enabled ?? false,
    },
  });
}

export function getSession(sessionId: string): Promise<Session> {
  return request<Session>(`/sessions/${encodeURIComponent(sessionId)}`);
}

export async function deleteSession(sessionId: string): Promise<void> {
  await request<void>(`/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}

export function getHealth(): Promise<Health> {
  return request<Health>("/health");
}

export function getModels(): Promise<ModelsInfo> {
  return request<ModelsInfo>("/models");
}

export function getSettings(token: string): Promise<Settings> {
  return request<Settings>("/me/settings", { headers: authHeaders(token) });
}

export function putSettings(
  token: string,
  settings: Partial<Settings>,
): Promise<Settings> {
  return request<Settings>("/me/settings", {
    method: "PUT",
    headers: authHeaders(token),
    body: settings,
  });
}

/** Optional text-only sync, rejected by the server unless save_history is true. */
export function postHistory(
  token: string,
  entry: HistoryCreateRequest,
): Promise<HistoryEntry> {
  return request<HistoryEntry>("/me/history", {
    method: "POST",
    headers: authHeaders(token),
    body: entry,
  });
}

export function getHistory(
  token: string,
  params: { limit?: number; offset?: number } = {},
): Promise<HistoryEntry[]> {
  const search = new URLSearchParams();
  if (params.limit !== undefined) search.set("limit", String(params.limit));
  if (params.offset !== undefined) search.set("offset", String(params.offset));
  const query = search.toString();

  return request<unknown>(`/me/history${query ? `?${query}` : ""}`, {
    headers: authHeaders(token),
  }).then(normalizeHistory);
}
