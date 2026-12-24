import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";

export async function GET() {
  const origin = process.env.CAREERLENS_API_INTERNAL_URL ?? "http://127.0.0.1:8000";
  try {
    const upstream = await fetch(`${origin}/health/ready`, {
      cache: "no-store",
      signal: AbortSignal.timeout(2000),
    });
    const body: unknown = await upstream.json();
    return NextResponse.json(body, { status: upstream.status });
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
