export async function onRequest(context) {
  const url = new URL(context.request.url);
  const targetUrl = `https://api.ibo-ts.com${url.pathname}${url.search}`;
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
  return fetch(targetUrl, init);
}

