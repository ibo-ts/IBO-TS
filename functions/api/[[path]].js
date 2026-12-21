// NOTE: this file is currently DEAD CODE. Cloudflare Pages uses either
// _worker.js OR the functions/ directory for a deployment, never both --
// and pages/_worker.js exists in this project, so Cloudflare ignores
// everything under functions/ entirely. The real API/health proxy logic
// lives in pages/_worker.js's fetch handler.
//
// This file is kept only so a future `git blame` / search doesn't lose the
// history of the proxy logic having once lived here. If pages/_worker.js
// is ever removed, this file (and a matching functions/healthz.js /
// functions/readyz.js) would need to be reintroduced to keep the API
// reachable.
export async function onRequest(context) {
  const url = new URL(context.request.url);
  const backendOrigin = (context.env && context.env.BACKEND_API_ORIGIN) || 'https://ibo-ts-production.up.railway.app';
  const targetUrl = `${backendOrigin}${url.pathname}${url.search}`;
  const headers = new Headers(context.request.headers);
  headers.set('X-Forwarded-Host', url.hostname);
  const init = { method: context.request.method, headers, redirect: 'manual' };
  if (!['GET', 'HEAD'].includes(context.request.method)) init.body = context.request.body;
  return fetch(targetUrl, init);
}
