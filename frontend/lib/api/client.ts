import type { components } from "./schema";

export type ReadinessResponse = components["schemas"]["ReadinessResponse"];

export type ApiError = components["schemas"]["ErrorEnvelope"];

export async function getReadiness(): Promise<ReadinessResponse> {
  const response = await fetch("/api/health/ready", {
    cache: "no-store",
    headers: { "x-request-id": crypto.randomUUID() },
  });
  const body: unknown = await response.json();
  if (!response.ok) {
    if (isApiError(body)) throw new Error(body.message);
    throw new Error("The local API is unavailable.");
  }
  if (!isReadinessResponse(body)) throw new Error("The API returned an invalid readiness response.");
  return body;
}

function isApiError(value: unknown): value is ApiError {
  return (
    typeof value === "object" &&
    value !== null &&
    "code" in value &&
    typeof value.code === "string" &&
    "message" in value &&
    typeof value.message === "string" &&
    "request_id" in value &&
    typeof value.request_id === "string" &&
    "details" in value &&
    typeof value.details === "object" &&
    value.details !== null
  );
}

function isReadinessResponse(value: unknown): value is ReadinessResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "status" in value &&
    (value.status === "ready" || value.status === "not_ready") &&
    "checks" in value &&
    typeof value.checks === "object" &&
    value.checks !== null &&
    "request_id" in value &&
    typeof value.request_id === "string"
  );
}
