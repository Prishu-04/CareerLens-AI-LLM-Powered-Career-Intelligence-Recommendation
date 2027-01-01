import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";
const allowed: Array<[string, RegExp]> = [
  ["GET", /^health\/ready$/], ["GET", /^features$/], ["GET", /^me$/],
  ["GET", /^demo\/(dashboard|profile|essays|skill-gap)$/], ["POST", /^demo\/(chat|recommendations)$/],
  ["GET", /^roles$/], ["GET", /^roles\/[A-Za-z0-9._-]+(?:\/skill-gap)?$/], ["GET", /^skill-gap$/],
  ["POST", /^recommendations$/], ["GET", /^recommendations\/[A-Za-z0-9-]+$/],
  ["GET", /^companies$/], ["GET", /^companies\/[A-Za-z0-9._-]+(?:\/insights)?$/], ["GET", /^insights$/], ["GET", /^compare$/], ["POST", /^companies\/compare$/],
  ["GET", /^dashboard$/], ["PUT", /^saved-roles\/[A-Za-z0-9._-]+$/], ["DELETE", /^saved-roles\/[A-Za-z0-9._-]+$/], ["POST", /^feedback$/],
  ["GET", /^profile$/], ["PUT", /^profile(?:\/claims)?$/], ["DELETE", /^profile$/],
  ["POST", /^uploads$/], ["GET", /^uploads\/[A-Za-z0-9-]+(?:\/claims)?$/], ["POST", /^uploads\/[A-Za-z0-9-]+\/extract$/], ["DELETE", /^uploads\/[A-Za-z0-9-]+$/],
  ["GET", /^essays$/], ["POST", /^essays$/], ["GET", /^essays\/[A-Za-z0-9-]+$/], ["PUT", /^essays\/[A-Za-z0-9-]+$/], ["DELETE", /^essays\/[A-Za-z0-9-]+$/], ["POST", /^essays\/[A-Za-z0-9-]+\/analyze$/],
  ["GET", /^chat\/sessions$/], ["POST", /^chat\/sessions$/], ["GET", /^chat\/sessions\/[A-Za-z0-9-]+(?:\/messages)?$/], ["POST", /^chat\/sessions\/[A-Za-z0-9-]+\/messages$/], ["DELETE", /^chat\/sessions\/[A-Za-z0-9-]+$/],
   ["GET", /^jobs\/[A-Za-z0-9-]+$/], ["GET", /^deletions\/[A-Za-z0-9-]+$/], ["DELETE", /^me$/], ["POST", /^auth\/(login|password|logout)$/],
   ["GET", /^admin\/(corpus|corpus\/events|jobs|metrics|models)$/], ["POST", /^admin\/corpus\/(import|reindex)$/], ["POST", /^admin\/corpus\/[A-Za-z0-9._-]+\/withdraw$/], ["POST", /^admin\/companies\/[A-Za-z0-9._-]+\/refresh$/], ["POST", /^admin\/reviews\/[A-Za-z0-9._-]+\/withdraw$/],
];

type Context = { params: Promise<{ path: string[] }> };
// Leave room for multipart framing around a 5 MB document. Enforce the
// limit while streaming as well as on declared lengths.
async function boundedBody(request: Request, limit: number) {
  if (!request.body) return undefined;
  if (Number(request.headers.get("content-length")) > limit) return null;
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) {
        await reader.cancel();
        return null;
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const body = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.length;
  }
  return body;
}

async function forward(request: Request, context: Context) {
  const { path } = await context.params;
  const clean = path.join("/");
  if (path.some((part) => part === "." || part === ".." || !/^[A-Za-z0-9._-]+$/.test(part)) || !allowed.some(([method, pattern]) => method === request.method && pattern.test(clean))) {
    return NextResponse.json({ code: "not_found", message: "Route unavailable.", request_id: crypto.randomUUID(), details: {} }, { status: 404 });
  }
  const hosted = process.env.VERCEL === '1';
  const configured = process.env.CAREERLENS_API_INTERNAL_URL ?? (hosted ? '' : 'http://127.0.0.1:8000');
  const incoming = new URL(request.url);
  const headers = new Headers();
  for (const name of ["accept", "content-type", "origin", "x-csrf-token", "x-deletion-token", "idempotency-key"]) {
    const value = request.headers.get(name); if (value) headers.set(name, value);
  }
  const supplied = request.headers.get('x-request-id') ?? '';
  const id = /^[A-Za-z0-9._-]{1,64}$/.test(supplied) ? supplied : crypto.randomUUID();
  headers.set('x-request-id', id);
  const session = hosted ? /^__Host-session=/ : /^(?:__Host-)?session=/;
  const cookies = (request.headers.get('cookie') ?? '').split(';').map(s => s.trim()).filter(s => session.test(s));
  if (cookies.length && clean !== 'health/ready') headers.set('cookie', cookies.join('; '));
  const responseHeaders = {'x-request-id': id, 'cache-control': 'no-store'};
  const unavailable = (timeout = false) => NextResponse.json({code: timeout ? 'api_timeout' : 'api_unavailable', message: 'The API could not be reached.', request_id: id, details: {}}, {status: timeout ? 504 : 503, headers: responseHeaders});
  try {
    const base = new URL(configured);
    if (base.username || base.password || base.pathname !== '/' || base.search || base.hash ||
        (base.protocol !== 'https:' && (hosted || base.protocol !== 'http:')) || base.origin === incoming.origin) return unavailable();
    const upstreamPath = clean === "health/ready" ? "/health/ready" : `/api/v1/${clean}`;
    const body = await boundedBody(request, clean === "uploads" ? 6 * 1024 * 1024 : 1024 * 1024);
    if (body === null) return NextResponse.json({ code: "payload_too_large", message: "Request exceeds the size limit.", request_id: crypto.randomUUID(), details: {} }, { status: 413 });
    const upstream = await fetch(new URL(upstreamPath + incoming.search, base), {
      method: request.method, headers, body,
      cache: 'no-store', redirect: 'manual', signal: AbortSignal.any([request.signal, AbortSignal.timeout(clean === 'health/ready' ? 12000 : 30000)]),
    });
    if (upstream.status >= 300 && upstream.status < 400) return unavailable();
    if (clean === 'health/ready') {
      const { checks } = await upstream.json();
      if (typeof checks?.database !== 'boolean' || typeof checks.cache !== 'boolean') return unavailable();
      const ready = upstream.ok && checks.database;
      return NextResponse.json({status: ready ? 'ready' : 'not_ready', checks: {database: checks.database, cache: checks.cache}, request_id: id}, {status: ready ? 200 : 503, headers: responseHeaders});
    }
    if (upstream.status !== 204 && !upstream.headers.get('content-type')?.startsWith('application/json')) return unavailable();
    const out = new Headers(responseHeaders);
    for (const name of ["content-type", "retry-after"]) {
      const value = upstream.headers.get(name); if (value) out.set(name, value);
    }
    for (const cookie of upstream.headers.getSetCookie()) {
      if (session.test(cookie) && !/;\s*domain=/i.test(cookie)) out.append('set-cookie', cookie);
    }
    return new Response(upstream.body, { status: upstream.status, headers: out });
  } catch (error) {
    return unavailable(error instanceof Error && error.name === 'TimeoutError');
  }
}
export const GET = forward; export const POST = forward; export const PUT = forward; export const DELETE = forward; export const PATCH = forward;
