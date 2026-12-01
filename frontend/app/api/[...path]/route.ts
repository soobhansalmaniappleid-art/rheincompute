import { NextRequest, NextResponse } from "next/server";

export const dynamic = "force-dynamic";
const maxBodyBytes = 128 * 1024;

async function readBody(request: NextRequest): Promise<string | null> {
  const length = Number(request.headers.get("content-length") || 0);
  if (length > maxBodyBytes) return null;
  if (!request.body) return "";
  const reader = request.body.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  while (true) {
    const chunk = await reader.read();
    if (chunk.done) break;
    size += chunk.value.byteLength;
    if (size > maxBodyBytes) {
      await reader.cancel();
      return null;
    }
    chunks.push(chunk.value);
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return new TextDecoder().decode(bytes);
}

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  if (request.method !== "GET") {
    const origin = request.headers.get("origin");
    let validOrigin = false;
    try {
      validOrigin = !!origin && new URL(origin).host === request.headers.get("host");
    } catch {
      validOrigin = false;
    }
    if (!validOrigin) {
      return NextResponse.json({ detail: "Invalid origin" }, { status: 403 });
    }
  }
  const { path } = await context.params;
  const segments = path[0] === "v1" ? path.slice(1) : path;
  const base = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";
  const route =
    segments.length === 1 && ["docs", "openapi.json"].includes(segments[0])
      ? `/api/${segments[0]}`
      : `/api/v1/${segments.map(encodeURIComponent).join("/")}`;
  const target = new URL(`${route}${request.nextUrl.search}`, base);
  const headers = new Headers();
  const cookie = request.headers.get("cookie");
  if (cookie) headers.set("cookie", cookie);
  if (request.method !== "GET") {
    headers.set("content-type", "application/json");
    headers.set("x-rhein-request", "web");
  }
  let upstream: Response;
  const body = request.method === "GET" ? undefined : await readBody(request);
  if (body === null) return NextResponse.json({ detail: "Request body exceeds 128 KiB" }, { status: 413 });
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ detail: "Service temporarily unavailable" }, { status: 503 });
  }
  const response = new NextResponse(upstream.body, { status: upstream.status });
  const contentType = upstream.headers.get("content-type");
  if (contentType) response.headers.set("content-type", contentType);
  const setCookie = upstream.headers.get("set-cookie");
  if (setCookie) response.headers.set("set-cookie", setCookie);
  for (const name of ["x-request-id", "retry-after"]) {
    const value = upstream.headers.get(name);
    if (value) response.headers.set(name, value);
  }
  response.headers.set("cache-control", "no-store");
  return response;
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as PUT, proxy as DELETE };
