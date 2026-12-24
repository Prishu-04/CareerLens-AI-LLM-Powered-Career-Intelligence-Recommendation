import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const origin = process.env.CAREERLENS_API_INTERNAL_URL ?? "http://127.0.0.1:8000";
  const suppliedRequestId = request.headers.get("x-request-id");
  const requestId = suppliedRequestId && /^[A-Za-z0-9._-]{1,64}$/.test(suppliedRequestId)
    ? suppliedRequestId
    : crypto.randomUUID();
  try {
    const upstream = await fetch(`${origin}/health/ready`, {
      cache: "no-store",
      signal: AbortSignal.timeout(2000),
      headers: { "x-request-id": requestId },
    });
    const body: unknown = await upstream.json();
    return NextResponse.json(body, {
      status: upstream.status,
      headers: { "x-request-id": upstream.headers.get("x-request-id") ?? requestId },
    });
  } catch {
    return NextResponse.json(
      {
        code: "api_unavailable",
        message: "The local API is unavailable.",
        request_id: crypto.randomUUID(),
        details: {},
      },
      { status: 503 },
    );
  }
}
