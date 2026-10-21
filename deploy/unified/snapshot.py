#!/usr/bin/env python3
"""State persistence for the unified single-container deployment.

Ephemeral hosts (Render free, etc.) wipe the filesystem on every restart.
This script keeps a compact snapshot of the mutable state (backend SQLite DB +
scanner signal journal) on a single-commit git branch (force-updated, so the
repo never grows) and restores it on boot.

Usage:
  python snapshot.py restore     # one-shot restore (called at boot)
  python snapshot.py once        # one snapshot now
  python snapshot.py loop        # snapshot every SNAPSHOT_SECONDS (default 180)
"""
from __future__ import annotations

import base64
import io
import json
import os
import signal
import sqlite3
import sys
import tarfile
import time
import urllib.error
import urllib.request

REPO = os.environ.get("GH_STATE_REPO", "irancoincfb-star/IBO-TS")
BRANCH = os.environ.get("GH_STATE_BRANCH", "live-state")
FILE = "state.tar.gz"
TOKEN = os.environ.get("GH_STATE_TOKEN") or os.environ.get("GH_TOKEN") or ""
API = "https://api.github.com"
DATA_DIR = "/app/data"
SCANNER_DIR = "/app/scanner_data"


def req(method: str, path: str, body: dict | None = None, raw: bool = False,
        timeout: int = 30):
    url = path if path.startswith("http") else API + path
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Authorization", f"Bearer {TOKEN}")
    r.add_header("Accept", "application/vnd.github+json")
    if data is not None:
        r.add_header("Content-Type", "application/json")
    if raw:
        r.add_header("Accept", "application/vnd.github.raw")
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        blob = resp.read()
    return blob if raw else json.loads(blob or b"{}")


def snapshot_bytes() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        db = os.path.join(DATA_DIR, "vault.db")
        if os.path.exists(db):
            tmp = "/tmp/vault-snapshot.db"
            src = sqlite3.connect(db)
            dst = sqlite3.connect(tmp)
            try:
                src.backup(dst)
            finally:
                src.close()
                dst.close()
            tar.add(tmp, arcname="data/vault.db")
            os.unlink(tmp)
        if os.path.isdir(SCANNER_DIR):
            for name in sorted(os.listdir(SCANNER_DIR)):
                p = os.path.join(SCANNER_DIR, name)
                if os.path.isfile(p) and os.path.getsize(p) < 50 * 1024 * 1024:
                    tar.add(p, arcname=f"scanner_data/{name}")
    return buf.getvalue()


def push(data: bytes) -> None:
    blob = req("POST", f"/repos/{REPO}/git/blobs",
               {"content": base64.b64encode(data).decode(), "encoding": "base64"})["sha"]
    tree = req("POST", f"/repos/{REPO}/git/trees",
               {"tree": [{"path": FILE, "mode": "100644", "type": "blob", "sha": blob}]})["sha"]
    commit = req("POST", f"/repos/{REPO}/git/commits",
                 {"message": f"state snapshot {time.strftime('%Y-%m-%d %H:%M:%SZ', time.gmtime())}",
                  "tree": tree, "parents": []})["sha"]
    try:
        req("POST", f"/repos/{REPO}/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": commit})
    except urllib.error.HTTPError as e:
        if e.code in (404, 409, 422):
            req("PATCH", f"/repos/{REPO}/git/refs/heads/{BRANCH}", {"sha": commit, "force": True})
        else:
            raise


def restore() -> int:
    """Restores last snapshot.

    Exit codes (entrypoint gates the snapshot loop on these):
      0 = restored OK (push loop allowed)
      3 = no snapshot on branch yet — fresh start (push loop allowed)
      1 = restore FAILED (push loop must stay DISABLED to protect last good state)
    """
    try:
        data = req("GET", f"/repos/{REPO}/contents/{FILE}?ref={BRANCH}", raw=True, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print("[snapshot] no state on branch yet — fresh start")
            return 3
        print(f"[snapshot] restore fetch failed: HTTP {e.code} — NOT pushing over remote state")
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"[snapshot] restore fetch failed: {e} — NOT pushing over remote state")
        return 1
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        os.makedirs(SCANNER_DIR, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            members = [m for m in tar.getmembers()
                       if m.name.startswith(("data/", "scanner_data/"))]
            for m in members:
                parts = m.name.split("/")
                if m.name.startswith("/") or ".." in parts:
                    raise ValueError(f"unsafe tar member: {m.name}")
            tar.extractall("/app", members=members)
    except Exception as e:  # noqa: BLE001
        print(f"[snapshot] restore extract failed: {e} — NOT pushing over remote state")
        return 1
    # Integrity gate: a corrupt restored DB must not replace the good remote state.
    db_path = os.path.join(DATA_DIR, "vault.db")
    if os.path.exists(db_path):
        try:
            con = sqlite3.connect(db_path)
            try:
                row = con.execute("PRAGMA quick_check").fetchone()
            finally:
                con.close()
            if not row or row[0] != "ok":
                raise RuntimeError(f"quick_check={row}")
        except Exception as e:  # noqa: BLE001
            print(f"[snapshot] restored DB corrupt ({e}) — moved aside, push loop DISABLED")
            try:
                os.replace(db_path, db_path + ".corrupt")
            except OSError:
                pass
            return 1
    print(f"[snapshot] restored {len(data)} bytes from {BRANCH}")
    return 0


def loop() -> None:
    interval = int(os.environ.get("SNAPSHOT_SECONDS", "180"))
    stopping = False

    def _stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    time.sleep(20)  # let services settle after boot
    while not stopping:
        try:
            push(snapshot_bytes())
            print(f"[snapshot] pushed state ({time.strftime('%H:%M:%S')})")
        except Exception as e:  # noqa: BLE001 - never kill the loop
            print(f"[snapshot] push failed: {e}")
        for _ in range(interval):
            if stopping:
                break
            time.sleep(1)


def main() -> int:
    if not TOKEN:
        print("[snapshot] GH_STATE_TOKEN missing — persistence disabled")
        return 0
    cmd = sys.argv[1] if len(sys.argv) > 1 else "once"
    if cmd == "restore":
        return restore()
    elif cmd == "loop":
        loop()
    else:
        push(snapshot_bytes())
        print("[snapshot] pushed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
