#!/usr/bin/env python3
"""Render.com automation (create free web service + deploy).

Prereqs (one-time, user, in Render dashboard):
  1. sign up with GitHub (no credit card needed for the free plan)
  2. grant Render access to the IBO-TS repository (GitHub App install)
  3. create an API key: Account Settings -> API Keys

Then:
  RENDER_API_KEY=rnd_... python3 tools/deploy/render_setup.py

Env values are read from /tmp/opencode/ibo_render_env.json (dict of KEY->value),
created separately (secrets never go to git). TUNNEL_TOKEN / GH_STATE_TOKEN are
also taken from that file.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.render.com/v1"
REPO = "https://github.com/irancoincfb-star/IBO-TS"
ENV_FILE = os.environ.get("RENDER_ENV_FILE", "/tmp/opencode/ibo_render_env.json")


def key() -> str:
    k = os.environ.get("RENDER_API_KEY", "")
    if not k:
        sys.exit("RENDER_API_KEY missing")
    return k


def req(method: str, path: str, body=None):
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(API + path, data=data, method=method)
    r.add_header("Authorization", f"Bearer {key()}")
    r.add_header("Content-Type", "application/json")
    r.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return json.loads(resp.read() or b"[]")
    except urllib.error.HTTPError as e:
        sys.exit(f"Render API {method} {path} -> {e.code}: {e.read().decode()[:500]}")


def main() -> None:
    env = json.load(open(ENV_FILE))
    env.setdefault("PORT", "10000")
    env.setdefault("RESTORE_ON_BOOT", "1")
    env.setdefault("SNAPSHOT_SECONDS", "180")

    owners = req("GET", "/owners")
    owner = owners[0]["owner"] if isinstance(owners, list) else owners["owner"]
    owner_id = owner["id"]
    print("owner:", owner_id, owner.get("name"))

    existing = req("GET", f"/services?ownerId={owner_id}&limit=50")
    svc = None
    for row in existing:
        s = row.get("service", row)
        if s.get("name") == "ibo-ts":
            svc = s
            break

    body = {
        "type": "web_service",
        "name": "ibo-ts",
        "ownerId": owner_id,
        "repo": REPO,
        "branch": "main",
        "autoDeploy": "no",
        "envVars": [{"key": k, "value": str(v)} for k, v in env.items()],
        "serviceDetails": {
            "runtime": "docker",
            "plan": "free",
            "region": os.environ.get("RENDER_REGION", "frankfurt"),
            "healthCheckPath": "/api/v1/signals/engine-status",
            "dockerDetails": {
                "dockerfilePath": "./deploy/unified/Dockerfile",
                "dockerContext": ".",
            },
        },
    }

    if not svc:
        created = req("POST", "/services", body)
        svc = created.get("service", created)
        print("created service", svc.get("id"))
    else:
        req("PATCH", f"/services/{svc['id']}", {k: body[k] for k in ("serviceDetails", "repo", "branch")})
        print("updated service", svc.get("id"))

    sid = svc["id"]
    # PUT /env-vars REPLACES the whole map — merge first so keys we don't
    # manage in this file (injected secrets) are never deleted.
    try:
        current = req("GET", f"/services/{sid}/env-vars") or []
    except Exception:  # noqa: BLE001
        current = []
    merged: dict = {}
    for e in current:
        k = (e or {}).get("key")
        if k:
            merged[k] = e.get("value") or ""
    merged.update({k: str(v) for k, v in env.items()})
    envs = [{"key": k, "value": v} for k, v in merged.items()]
    req("PUT", f"/services/{sid}/env-vars", envs)
    print(f"env vars pushed ({len(envs)} keys: {len(env)} managed, "
          f"{len(envs) - len(env)} preserved)")
    req("POST", f"/services/{sid}/deploys", {"clearCache": "do_not_clear"})
    print("deploy triggered")
    print("service url:", svc.get("serviceDetails", {}).get("url"))
    for _ in range(120):
        deploys = req("GET", f"/services/{sid}/deploys?limit=1")
        if deploys:
            d = deploys[0]["deploy"]
            print("deploy status:", d.get("status"))
            if d.get("status") in ("live", "build_failed", "canceled", "deactivated"):
                if d.get("status") != "live":
                    sys.exit(1)
                break
        time.sleep(15)
    print("LIVE:", svc.get("serviceDetails", {}).get("url"))


if __name__ == "__main__":
    main()
