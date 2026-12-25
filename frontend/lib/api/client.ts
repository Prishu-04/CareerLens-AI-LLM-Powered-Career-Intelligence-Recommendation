import type { components } from "./schema";

export type Schema = components["schemas"];
export type ApiError = Schema["ErrorEnvelope"];
export class ApiFailure extends Error {
  constructor(public status: number, public payload: ApiError | null) {
    super(payload?.message ?? (status === 0 ? "The API could not be reached." : `Request failed (${status}).`));
  }
}

export const queryKeys = {
  me: ["me"] as const,
  features: ["features"] as const,
  dashboard: ["dashboard"] as const,
  profile: ["profile"] as const,
  roles: (search: string) => ["roles", search] as const,
  role: (id: string) => ["role", id] as const,
  companies: (search: string) => ["companies", search] as const,
  company: (id: string, filters: string) => ["company", id, filters] as const,
  essays: ["essays"] as const,
  sessions: ["sessions"] as const,
  jobs: (id: string) => ["jobs", id] as const,
};

function requestId() {
  return typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
}

function isApiError(value: unknown): value is ApiError {
  return typeof value === "object" && value !== null && "code" in value && "message" in value && "request_id" in value;
}

export async function api<T>(path: string, options: {
  method?: string; body?: unknown; csrf?: string; idempotency?: string; signal?: AbortSignal; headers?: HeadersInit;
} = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set("x-request-id", requestId());
  if (options.body !== undefined && !(options.body instanceof FormData)) headers.set("content-type", "application/json");
  if (options.csrf) headers.set("x-csrf-token", options.csrf);
  if (options.idempotency) headers.set("idempotency-key", options.idempotency);
  let response: Response;
  try {
    response = await fetch(path.startsWith("/api/") ? path : `/api/v1${path}`, {
      method: options.method ?? "GET", credentials: "same-origin", cache: "no-store",
      headers, body: options.body === undefined ? undefined : options.body instanceof FormData ? options.body : JSON.stringify(options.body),
      signal: options.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiFailure(0, null);
  }
  if (response.status === 204) return undefined as T;
  const contentType = response.headers.get("content-type") ?? "";
  const value: unknown = contentType.includes("json") ? await response.json().catch(() => null) : await response.text();
  if (!response.ok) throw new ApiFailure(response.status, isApiError(value) ? value : null);
  return value as T;
}

export async function getReadiness() {
  return api<Schema["ReadinessResponse"]>("/health/ready");
}

export function newKey() { return crypto.randomUUID(); }

export async function pollJob(id: string, csrf: string, signal: AbortSignal, interval = 1200) {
  while (!signal.aborted) {
    const job = await api<Schema["Job"]>(`/jobs/${encodeURIComponent(id)}`, { csrf, signal });
    if (job.state === "succeeded" || job.state === "failed") return job;
    await new Promise<void>((resolve, reject) => {
      const timer = setTimeout(resolve, interval);
      signal.addEventListener("abort", () => { clearTimeout(timer); reject(new DOMException("Aborted", "AbortError")); }, { once: true });
    });
  }
  throw new DOMException("Aborted", "AbortError");
}
