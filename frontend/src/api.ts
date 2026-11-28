import { QueryClient } from "@tanstack/react-query";
import type { Session } from "./types";

let csrfToken: string | null = null;

export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message);
  }
}

export const client = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (attempt, error) => attempt < 1 && (!(error instanceof ApiError) || error.status >= 500),
      staleTime: 20_000,
    },
  },
});

export async function api<T>(path: string, options: {
  method?: string; body?: unknown; signal?: AbortSignal; headers?: HeadersInit;
} = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body !== undefined) headers.set("Content-Type", "application/json");
  if (csrfToken && options.method && options.method !== "GET") {
    headers.set("X-CSRF-Token", csrfToken);
  }
  const response = await fetch(`/api/v1${path}`, {
    method: options.method, headers, body: JSON.stringify(options.body),
    signal: options.signal, cache: "no-store", credentials: "same-origin",
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, data?.message ?? "The request could not be completed.");
  }
  return data as T;
}

export async function loadSession(signal: AbortSignal) {
  try {
    const session = await api<Session>("/auth/session", { signal });
    csrfToken = session.csrf_token;
    return session;
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      csrfToken = null;
      return null;
    }
    throw error;
  }
}

export function saveSession(session: Session | null) {
  csrfToken = session?.csrf_token ?? null;
  client.clear();
  client.setQueryData(["session"], session);
}

export async function refreshData() {
  await client.invalidateQueries({ predicate: (query) => query.queryKey[0] !== "session" });
}
