import { proxyToBackend } from '../_shared/backend-proxy.js';

export async function onRequest(context) {
  return proxyToBackend(context);
}
