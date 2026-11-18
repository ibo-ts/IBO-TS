"""Local verification of the 20 Google OAuth URLs (no Google Console access)."""

import urllib.parse
import urllib.request
import urllib.error

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36'}

ORIGINS = [
    'https://ibo-ts.ir', 'https://www.ibo-ts.ir', 'https://landing.ibo-ts.ir',
    'https://ibo-ts.com', 'https://www.ibo-ts.com', 'https://landing.ibo-ts.com',
    'http://localhost:3001', 'http://127.0.0.1:3001',
    'http://localhost', 'http://127.0.0.1',
]

HOSTS = [
    ('ibo-ts.ir', 'https'), ('www.ibo-ts.ir', 'https'), ('landing.ibo-ts.ir', 'https'),
    ('ibo-ts.com', 'https'), ('www.ibo-ts.com', 'https'), ('landing.ibo-ts.com', 'https'),
    ('localhost:3001', 'http'), ('127.0.0.1:3001', 'http'),
    ('localhost', 'http'), ('127.0.0.1', 'http'),
]


def get(url, headers=None):
    req = urllib.request.Request(url, headers={**UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.geturl(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.geturl(), dict(e.headers)
    except Exception as e:
        return 'ERR', str(e), {}


print('=== 10 JavaScript origins ===')
for url in ORIGINS:
    status, final, _ = get(url)
    print(f'{status!s:>5}  {url}  -> {final if final != url else ""}'[:160])

print('\n=== 10 redirect URIs (GET without code => 400 expected) ===')
for host, proto in HOSTS:
    url = f'https://{host}/api/v1/auth/google/callback' if proto == 'https' else f'http://{host}/api/v1/auth/google/callback'
    status, final, _ = get(url)
    print(f'{status!s:>5}  {url}'[:160])

print('\n=== backend /google/start with simulated hosts ===')
for host, proto in HOSTS:
    req = urllib.request.Request(
        'http://127.0.0.1:3001/api/v1/auth/google/start',
        headers={**UA, 'X-Forwarded-Host': host, 'X-Forwarded-Proto': proto},
    )
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    opener = urllib.request.build_opener(NoRedirect)
    try:
        resp = opener.open(req, timeout=20)
        status, location = resp.status, resp.headers.get('Location', '')
    except urllib.error.HTTPError as e:
        status, location = e.code, e.headers.get('Location', '')
    except Exception as e:
        status, location = 'ERR', str(e)
    expected = f'{proto}://{host}/api/v1/auth/google/callback'
    ok = status == 302 and 'redirect_uri=' in location and urllib.parse.quote(expected, safe='') in location
    parsed = urllib.parse.parse_qs(urllib.parse.urlparse(location).query).get('redirect_uri', [''])[0]
    print(f'{"OK" if ok else "FAIL"} [{status}] {host}: {parsed}')
