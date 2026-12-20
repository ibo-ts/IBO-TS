// Cloudflare Pages only forwards /api/* to the Railway backend by default
// (see functions/api/[[path]].js). The backend's liveness probe lives at
// /healthz, outside that prefix, so without this file every request to
// https://ibo-ts.com/healthz or https://ibo-ts.ir/healthz 404s on Pages'
// static hosting instead of reaching the backend. This file exists purely
// to extend the same proxy to that one extra path.
import { proxyToBackend } from './_shared/backend-proxy.js';

export async function onRequest(context) {
  return proxyToBackend(context);
}
