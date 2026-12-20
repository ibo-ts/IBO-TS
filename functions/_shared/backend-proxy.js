// Shared proxy logic used by functions/api/[[path]].js and the standalone
// health-probe functions (functions/healthz.js, functions/readyz.js), which
// exist because this Pages Function router only matches a path by its
// filename — [[path]].js under functions/api/ catches /api/*, but the
// backend also serves /healthz and /readyz outside that prefix.
export async function proxyToBackend(context) {
  const url = new URL(context.request.url);
  const host = url.hostname.toLowerCase();

  // Backend target resolution, in priority order:
  // 1. An explicit Pages environment variable (set per-environment in the
  //    Cloudflare dashboard: Settings -> Environment variables -> BACKEND_API_ORIGIN).
  //    This is the recommended path, since it lets the Railway backend URL
  //    change (redeploys, custom domain swaps) without a code edit here.
  // 2. A domain-specific default, so ibo-ts.ir and ibo-ts.com can point at
  //    different backend hostnames if they are ever split.
  // 3. The historical hardcoded fallback (api.ibo-ts.com), kept only so this
  //    keeps working if the env var isn't set yet.
  //
  // IMPORTANT: this hostname must actually be configured in Cloudflare DNS
  // (CNAME) to point at the Railway service, and must be covered by
  // ALLOWED_ORIGINS / CORS on the backend. If it silently fails to resolve
  // or times out, every proxied call will fail — and the frontend must show
  // a loading/error state, never fabricated numbers, when that happens.
  const domainDefaults = {
    'ibo-ts.ir': 'https://api.ibo-ts.ir',
    'www.ibo-ts.ir': 'https://api.ibo-ts.ir',
    'ibo-ts.com': 'https://api.ibo-ts.com',
    'www.ibo-ts.com': 'https://api.ibo-ts.com',
  };
  const backendOrigin =
    (context.env && context.env.BACKEND_API_ORIGIN) ||
    domainDefaults[host] ||
    'https://api.ibo-ts.com';

  const targetUrl = `${backendOrigin}${url.pathname}${url.search}`;
  const headers = new Headers(context.request.headers);
  headers.set('X-Forwarded-Host', url.hostname);
  const init = {
    method: context.request.method,
    headers,
    redirect: 'manual',
  };
  if (!['GET', 'HEAD'].includes(context.request.method)) {
    init.body = context.request.body;
  }

  try {
    return await fetch(targetUrl, init);
  } catch (err) {
    // Backend unreachable (DNS, TLS, timeout, etc). Return an explicit,
    // machine-readable failure instead of letting the request hang or
    // throw an opaque error — callers must treat this as "no data", never
    // as an excuse to show placeholder numbers.
    return new Response(
      JSON.stringify({
        status: 'error',
        error: 'backend_unreachable',
        detail: String(err && err.message ? err.message : err),
      }),
      {
        status: 502,
        headers: { 'content-type': 'application/json; charset=utf-8' },
      }
    );
  }
}
