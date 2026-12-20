// Same reasoning as functions/healthz.js: the backend's readiness probe at
// /readyz is outside the /api/* prefix that functions/api/[[path]].js
// proxies, so it needs its own matching Pages Function.
import { proxyToBackend } from './_shared/backend-proxy.js';

export async function onRequest(context) {
  return proxyToBackend(context);
}
