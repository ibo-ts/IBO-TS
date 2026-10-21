#!/usr/bin/env python3
"""Cloudflare tunnel management for the Render cutover.

Subcommands
  create            create tunnel "ibo-ts-render", set its ingress to the
                    unified container (127.0.0.1:$PORT) and print its token
  cutover           point ibo-ts.com / www / scanner CNAMEs at the render
                    tunnel (instant switch; old tunnel stays as cold standby)
  revert            point the CNAMEs back at the original codespace tunnel
  status            show tunnel list + current DNS targets

CF credentials are read from $CF_API_TOKEN or /tmp/opencode/cf_token.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

API = "https://api.cloudflare.com/client/v4"
ACC = os.environ.get("CF_ACCOUNT_ID", "8bee78835936be738d5daaa3dbc9e796")
ZONE = os.environ.get("CF_ZONE_ID", "2445891ff6b3514834aa321d04e1397e")
ORIGINAL = "53611e87-3b5a-4a5f-8f6a-c187f5ee6bdb"
RENDER_TUNNEL = "ibo-ts-render"
PORT = int(os.environ.get("UNIFIED_PORT", "10000"))
STATE = "/tmp/opencode/render_tunnel.json"


def token() -> str:
    t = os.environ.get("CF_API_TOKEN", "")
    if not t and os.path.exists("/tmp/opencode/cf_token"):
        t = open("/tmp/opencode/cf_token").read().strip()
    if not t:
        sys.exit("CF_API_TOKEN missing")
    return t


def req(method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(API + path, data=data, method=method)
    r.add_header("Authorization", f"Bearer {token()}")
    r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=30) as resp:
        out = json.loads(resp.read() or b"{}")
    if not out.get("success"):
        sys.exit(f"CF error on {path}: {out.get('errors')}")
    return out["result"]


def find_tunnel(name: str):
    for t in req("GET", f"/accounts/{ACC}/cfd_tunnel?is_deleted=false&name={name}"):
        if t.get("name") == name:
            return t
    return None


def tunnel_token(tid: str) -> str:
    return req("GET", f"/accounts/{ACC}/cfd_tunnel/{tid}/token")


def create() -> None:
    t = find_tunnel(RENDER_TUNNEL)
    if not t:
        t = req("POST", f"/accounts/{ACC}/cfd_tunnel", {"name": RENDER_TUNNEL, "config_src": "cloudflare"})
        print(f"created tunnel {t['id']}")
    tid = t["id"]
    ingress = {
        "config": {
            "ingress": [
                {"hostname": "ibo-ts.com", "service": f"http://127.0.0.1:{PORT}"},
                {"hostname": "www.ibo-ts.com", "service": f"http://127.0.0.1:{PORT}"},
                {"hostname": "scanner.ibo-ts.com", "service": f"http://127.0.0.1:{PORT}"},
                {"service": "http_status:404"},
            ]
        }
    }
    req("PUT", f"/accounts/{ACC}/cfd_tunnel/{tid}/configurations", ingress)
    tok = tunnel_token(tid)
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump({"render_tunnel_id": tid, "token": tok}, open(STATE, "w"))
    os.chmod(STATE, 0o600)
    print(f"render tunnel id: {tid}")
    print(f"TUNNEL_TOKEN={tok}")


def dns_records():
    return [r for r in req("GET", f"/zones/{ZONE}/dns_records?per_page=50")
            if r["name"] in ("ibo-ts.com", "www.ibo-ts.com", "scanner.ibo-ts.com")
            and r["type"] == "CNAME"]


def switch_to(tid: str) -> None:
    target = f"{tid}.cfargotunnel.com"
    for r in dns_records():
        req("PATCH", f"/zones/{ZONE}/dns_records/{r['id']}", {"content": target})
        print(f"{r['name']} -> {target}")


def cutover() -> None:
    t = find_tunnel(RENDER_TUNNEL)
    if not t:
        sys.exit("render tunnel missing — run `create` first")
    switch_to(t["id"])


def revert() -> None:
    switch_to(ORIGINAL)


def status() -> None:
    for t in req("GET", f"/accounts/{ACC}/cfd_tunnel?is_deleted=false"):
        print(f"tunnel {t['id']} {t['name']} status={t.get('status')}")
    print("--- DNS:")
    for r in req("GET", f"/zones/{ZONE}/dns_records?per_page=50"):
        if r["type"] == "CNAME" and r["name"] in ("ibo-ts.com", "www.ibo-ts.com", "scanner.ibo-ts.com"):
            print(f"{r['name']} -> {r['content']}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"create": create, "cutover": cutover, "revert": revert, "status": status}[cmd]()
