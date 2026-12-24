export type ReadinessResponse = {
  status: "ready" | "not_ready";
  checks: Record<string, boolean>;
  request_id: string;
};

export type ApiError = {
  code: string;
  message: string;
  request_id: string;
  details: Record<string, unknown>;
};

export async function getReadiness(): Promise<ReadinessResponse> {
  const response = await fetch("/api/health/ready", { cache: "no-store" });
  const body: unknown = await response.json();
  if (!response.ok) {
    if (isApiError(body)) throw new Error(body.message);
    throw new Error("The local API is unavailable.");
  }
  if (!isReadinessResponse(body)) throw new Error("The API returned an invalid readiness response.");
  return body;
}

function isApiError(value: unknown): value is ApiError {
  return typeof value === "object" && value !== null && "code" in value && "message" in value;
}

function isReadinessResponse(value: unknown): value is ReadinessResponse {
  return (
    typeof value === "object" &&
    value !== null &&
    "status" in value &&
    "checks" in value &&
    "request_id" in value
  );
}
