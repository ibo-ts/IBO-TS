#!/usr/bin/env python3
"""Deploy/update a free Cloudflare Worker cron that keeps a free host awake.

Free hosts (Render) spin down after ~15 min without *inbound* traffic. Traffic
arriving through the cloudflared tunnel is outbound-only from the host's point
of view, so an external pinger is required. Workers cron is free and reliable.

Usage:
  python3 tools/deploy/cf_ping_worker.py https://ibo-ts.onrender.com
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

API = "https://api.cloudflare.com/client/v4"
ACC = os.environ.get("CF_ACCOUNT_ID", "8bee78835936be738d5daaa3dbc9e796")
NAME = "ibo-ts-keepalive"

SCRIPT = """\
addEventListener('scheduled', (event) => {
  event.waitUntil((async () => {
    for (const u of %s) {
      try { await fetch(u, { cf: { cacheTtl: 0 } }); } catch (e) {}
    }
  })());
});
addEventListener('fetch', (event) => {
  event.respondWith(new Response('ibo-ts keepalive pong', { headers: { 'content-type': 'text/plain' } }));
});
"""


def token() -> str:
    t = os.environ.get("CF_API_TOKEN", "")
    if not t and os.path.exists("/tmp/opencode/cf_token"):
        t = open("/tmp/opencode/cf_token").read().strip()
    if not t:
        sys.exit("CF_API_TOKEN missing")
    return t


def req(method: str, path: str, body=None, ctype="application/json"):
    data = body if isinstance(body, bytes) else (None if body is None else json.dumps(body).encode())
    r = urllib.request.Request(API + path, data=data, method=method)
    r.add_header("Authorization", f"Bearer {token()}")
    r.add_header("Content-Type", ctype)
    with urllib.request.urlopen(r, timeout=30) as resp:
        out = json.loads(resp.read() or b"{}")
    if not out.get("success"):
        sys.exit(f"CF error {path}: {out.get('errors')}")
    return out["result"]


def main() -> None:
    urls = sys.argv[1:]
    if not urls:
        sys.exit("usage: cf_ping_worker.py URL [URL...]")
    script = SCRIPT % json.dumps(urls)
    req("PUT", f"/accounts/{ACC}/workers/scripts/{NAME}", script.encode(), "application/javascript")
    req("PUT", f"/accounts/{ACC}/workers/scripts/{NAME}/schedules", {"crons": ["*/10 * * * *"]})
    print(f"worker {NAME} deployed; cron */10 * * * * -> {urls}")


if __name__ == "__main__":
    main()
