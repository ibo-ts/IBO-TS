export interface Env {
  API_ORIGIN?: string;
}

const HOP_BY_HOP_HEADERS = [
  "connection",
  "keep-alive",
  "proxy-authenticate",
  "proxy-authorization",
  "te",
  "trailer",
  "transfer-encoding",
  "upgrade",
];

function getApiOrigin(env: Env): URL | Response {
  const raw = env.API_ORIGIN?.trim();
  if (!raw) {
    return Response.json(
      { detail: "Backend API is not configured for this Pages deployment." },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }

  try {
    const origin = new URL(raw);
    if (
      origin.protocol !== "https:" ||
      origin.username ||
      origin.password ||
      origin.pathname !== "/" ||
      origin.search ||
      origin.hash
    ) {
      throw new Error("API_ORIGIN must be a bare HTTPS origin.");
    }
    return origin;
  } catch {
    return Response.json(
      { detail: "Backend API configuration is invalid." },
      { status: 500, headers: { "Cache-Control": "no-store" } },
    );
  }
}

export async function proxyToApi(request: Request, env: Env): Promise<Response> {
  const configuredOrigin = getApiOrigin(env);
  if (configuredOrigin instanceof Response) return configuredOrigin;

  const incoming = new URL(request.url);
  if (incoming.origin === configuredOrigin.origin) {
    return Response.json(
      { detail: "API_ORIGIN must point to the backend, not this Pages site." },
      { status: 500, headers: { "Cache-Control": "no-store" } },
    );
  }

  const upstreamUrl = new URL(incoming.pathname + incoming.search, configuredOrigin);
  const headers = new Headers(request.headers);
  const isWebSocket = headers.get("upgrade")?.toLowerCase() === "websocket";

  for (const name of HOP_BY_HOP_HEADERS) {
    if (isWebSocket && (name === "connection" || name === "upgrade")) continue;
    headers.delete(name);
  }
  headers.delete("host");
  headers.set("x-forwarded-host", incoming.host);
  headers.set("x-forwarded-proto", "https");

  // Keep the browser's method, body, bearer token and cookies intact.
  // Do not cache API responses: authentication and account data are private.
  const upstreamRequest = new Request(upstreamUrl, {
    method: request.method,
    headers,
    body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
    redirect: "manual",
    // Required by the Fetch API when forwarding a streamed request body.
    ...(request.method !== "GET" && request.method !== "HEAD" ? { duplex: "half" as const } : {}),
  });

  try {
    const upstream = await fetch(upstreamRequest);
    // A 101 WebSocket handshake must be returned untouched; wrapping it in a
    // regular Response would invalidate the upgrade response.
    if (isWebSocket) return upstream;

    const responseHeaders = new Headers(upstream.headers);
    for (const name of HOP_BY_HOP_HEADERS) {
      if (isWebSocket && (name === "connection" || name === "upgrade")) continue;
      responseHeaders.delete(name);
    }
    responseHeaders.set("Cache-Control", "no-store");
    responseHeaders.delete("access-control-allow-origin");
    responseHeaders.delete("access-control-allow-credentials");

    return new Response(upstream.body, {
      status: upstream.status,
      statusText: upstream.statusText,
      headers: responseHeaders,
    });
  } catch {
    return Response.json(
      { detail: "Backend API is temporarily unavailable." },
      { status: 502, headers: { "Cache-Control": "no-store" } },
    );
  }
}
