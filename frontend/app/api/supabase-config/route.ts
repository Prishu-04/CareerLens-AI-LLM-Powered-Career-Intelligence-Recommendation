export const dynamic = "force-dynamic";

export function GET() {
  const url = process.env.SUPABASE_URL?.trim() ?? "";
  const publishableKey = process.env.SUPABASE_PUBLISHABLE_KEY?.trim() ?? "";
  return Response.json(
    { configured: Boolean(url && publishableKey), url, publishableKey },
    { headers: { "Cache-Control": "no-store" } },
  );
}
