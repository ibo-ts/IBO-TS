#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Step 5: Management Panel
# Run as root after 04-monitoring.sh
# ==============================================================
set -euo pipefail

LOG_FILE="/var/log/ibo-ts-provision-05.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== [$(date)] Starting Management Panel Setup ==="

PANEL_DIR="/opt/ibo-ts/panel"
mkdir -p "$PANEL_DIR"/{templates,static,modules}
chown -R ibo-ts:ibo-ts "$PANEL_DIR"

# ─── Panel Requirements ─────────────────────────────────────
cat > "$PANEL_DIR/requirements.txt" <<'EOF'
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
jinja2>=3.1.0
httpx>=0.27.0
psutil>=6.0.0
python-dotenv>=1.0.1
itsdangerous>=2.2.0
python-multipart>=0.0.9
EOF

# ─── Panel Main Application ─────────────────────────────────
cat > "$PANEL_DIR/main.py" <<'PYEOF'
"""IBO-TS Management Panel — secure, Persian, mobile-first admin UI."""
import os
import json
import hmac
import time
import hashlib
import secrets
import subprocess
import datetime
from pathlib import Path
from typing import Optional

import psutil
import httpx
from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

PANEL_DIR = Path(__file__).resolve().parent
BASE_DIR = Path(os.getenv("IBO_BASE_DIR", str(PANEL_DIR.parent)))
COMPOSE_FILES = [
    "-f", str(BASE_DIR / "docker-compose.yml"),
    "-f", str(BASE_DIR / "docker-compose.override.yml"),
]

PANEL_USER = os.getenv("PANEL_USER", "admin")
PANEL_PASSWORD_HASH = os.getenv("PANEL_PASSWORD_HASH", "")
PANEL_SECRET = os.getenv("PANEL_SECRET", secrets.token_hex(32))

app = FastAPI(title="IBO-TS Management Panel", docs_url=None, redoc_url=None)
app.add_middleware(SessionMiddleware, secret_key=PANEL_SECRET, max_age=3600)
app.mount("/panel-static", StaticFiles(directory=str(PANEL_DIR / "static")), name="panel-static")
templates = Jinja2Templates(directory=str(PANEL_DIR / "templates"))


def hash_password(pw: str) -> str:
    return hashlib.sha256((pw + PANEL_SECRET).encode()).hexdigest()


def require_auth(request: Request):
    if not request.session.get("user"):
        raise HTTPException(status_code=status.HTTP_302_FOUND, headers={"Location": "/login"})
    return request.session["user"]


def run(cmd: list, timeout: int = 30) -> dict:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {"ok": r.returncode == 0, "out": r.stdout.strip(), "err": r.stderr.strip(), "code": r.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "out": "", "err": "timeout", "code": -1}
    except Exception as e:
        return {"ok": False, "out": "", "err": str(e), "code": -1}


def docker_ps() -> list:
    r = run(["docker", "ps", "-a", "--format", "{{.Names}}\t{{.Status}}\t{{.Image}}"])
    rows = []
    for line in r["out"].splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            rows.append({"name": parts[0], "status": parts[1], "image": parts[2] if len(parts) > 2 else ""})
    return rows


def system_stats() -> dict:
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    return {
        "cpu_pct": psutil.cpu_percent(interval=0.5),
        "cpu_count": psutil.cpu_count(),
        "mem_pct": mem.percent,
        "mem_used_gb": round(mem.used / 1e9, 2),
        "mem_total_gb": round(mem.total / 1e9, 2),
        "disk_pct": disk.percent,
        "disk_used_gb": round(disk.used / 1e9, 2),
        "disk_total_gb": round(disk.total / 1e9, 2),
        "load": [round(x, 2) for x in os.getloadavg()],
        "uptime_h": round((time.time() - psutil.boot_time()) / 3600, 1),
    }


async def api_health() -> dict:
    out = {}
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in [
            ("backend", "http://backend:3001/api/v1/signals/engine-status"),
            ("scanner", "http://scanner:5500/api/status"),
        ]:
            try:
                r = await client.get(url)
                out[name] = {"ok": r.status_code == 200, "code": r.status_code}
            except Exception as e:
                out[name] = {"ok": False, "code": 0, "error": str(e)[:120]}
    return out


def db_info() -> dict:
    db = BASE_DIR / "data" / "vault.db"
    if not db.exists():
        return {"exists": False}
    r = run(["docker", "exec", "ibo-ts-backend", "sqlite3", "/app/data/vault.db",
             "SELECT (SELECT COUNT(*) FROM users)||'|'||(SELECT COUNT(*) FROM subscriptions)||'|'||(SELECT COUNT(*) FROM user_exchange_credentials);"])
    users = subs = creds = 0
    if r["ok"] and "|" in r["out"]:
        try:
            users, subs, creds = [int(x) for x in r["out"].split("|")]
        except Exception:
            pass
    return {"exists": True, "size_mb": round(db.stat().st_size / 1e6, 2),
            "users": users, "subscriptions": subs, "credentials": creds}


def backup_list() -> list:
    bdir = BASE_DIR / "backups"
    if not bdir.exists():
        return []
    rows = []
    for f in sorted(bdir.glob("*.age"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]:
        st = f.stat()
        rows.append({"name": f.name, "size_mb": round(st.st_size / 1e6, 2),
                     "at": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")})
    return rows


def git_info() -> dict:
    r = run(["git", "-C", str(BASE_DIR), "log", "-1", "--format=%h|%s|%ci|%an"])
    parts = (r["out"] or "").split("|")
    branch = run(["git", "-C", str(BASE_DIR), "branch", "--show-current"])["out"]
    return {"branch": branch, "commit": parts[0] if parts else "", "subject": parts[1] if len(parts) > 1 else "",
            "date": parts[2] if len(parts) > 2 else "", "author": parts[3] if len(parts) > 3 else ""}


# ─── Auth ───────────────────────────────────────────────────
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"request": request, "error": None})


@app.post("/login")
async def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    expected = PANEL_PASSWORD_HASH or hash_password(os.getenv("PANEL_PASSWORD", "changeme"))
    if username == PANEL_USER and hmac.compare_digest(hash_password(password), expected):
        request.session["user"] = username
        return RedirectResponse("/", status_code=302)
    return templates.TemplateResponse(request=request, name="login.html", context={"request": request, "error": "نام کاربری یا رمز عبور اشتباه است"}, status_code=401)


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=302)


# ─── Dashboard ──────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, user: str = Depends(require_auth)):
    return templates.TemplateResponse(request=request, name="dashboard.html", context={
        "request": request, "user": user,
        "stats": system_stats(), "containers": docker_ps(),
        "health": await api_health(), "db": db_info(),
        "backups": backup_list(), "git": git_info(),
        "now": datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    })


@app.get("/api/status")
async def api_status(user: str = Depends(require_auth)):
    return {"stats": system_stats(), "containers": docker_ps(),
            "health": await api_health(), "db": db_info(), "git": git_info()}


# ─── Services ───────────────────────────────────────────────
@app.post("/api/service/{action}")
async def service_action(action: str, request: Request, user: str = Depends(require_auth)):
    allowed = {"start", "stop", "restart", "reload"}
    if action not in allowed:
        raise HTTPException(400, "invalid action")
    body = await request.json()
    service = body.get("service", "")
    if service not in {"backend", "scanner", "nginx", "cloudflared", "deployer"}:
        raise HTTPException(400, "invalid service")
    if action == "restart":
        r = run(["docker", "compose", *COMPOSE_FILES, "restart", service], timeout=120)
    elif action in ("start",):
        r = run(["docker", "compose", *COMPOSE_FILES, "up", "-d", "--no-deps", service], timeout=120)
    elif action == "stop":
        r = run(["docker", "compose", *COMPOSE_FILES, "stop", service], timeout=120)
    else:
        r = run(["docker", "exec", f"ibo-ts-{service}", "nginx", "-s", "reload"], timeout=30)
    return {"result": r, "action": action, "service": service}


@app.get("/api/service/{service}/logs")
async def service_logs(service: str, user: str = Depends(require_auth), lines: int = 100):
    if service not in {"backend", "scanner", "nginx", "cloudflared", "deployer"}:
        raise HTTPException(400, "invalid service")
    r = run(["docker", "logs", "--tail", str(min(lines, 500)), f"ibo-ts-{service}"], timeout=15)
    return {"logs": (r["out"] + "\n" + r["err"]).strip()}


# ─── Database ───────────────────────────────────────────────
@app.post("/api/db/backup")
async def db_backup(user: str = Depends(require_auth)):
    r = run([str(BASE_DIR / "tools" / "backup.sh")], timeout=300)
    return {"result": r, "backups": backup_list()}


@app.post("/api/db/integrity")
async def db_integrity(user: str = Depends(require_auth)):
    r = run(["docker", "exec", "ibo-ts-backend", "python3", "-c", 'import sqlite3; print(sqlite3.connect("/app/data/vault.db").execute("PRAGMA integrity_check").fetchone()[0])'], timeout=60)
    return {"result": r}


# ─── GitHub / Deploy ────────────────────────────────────────
@app.post("/api/deploy")
async def deploy(user: str = Depends(require_auth)):
    r1 = run(["git", "-C", str(BASE_DIR), "pull", "origin", "main"], timeout=120)
    if not r1["ok"]:
        return {"result": r1, "stage": "pull"}
    r2 = run(["docker", "compose", *COMPOSE_FILES, "build"], timeout=900)
    if not r2["ok"]:
        return {"result": r2, "stage": "build"}
    r3 = run(["docker", "compose", *COMPOSE_FILES, "up", "-d"], timeout=300)
    return {"pull": r1, "build": r2, "up": r3, "git": git_info()}


@app.get("/api/git")
async def git_status(user: str = Depends(require_auth)):
    fetch = run(["git", "-C", str(BASE_DIR), "fetch", "origin"], timeout=60)
    behind = run(["git", "-C", str(BASE_DIR), "rev-list", "--count", "HEAD..origin/main"], timeout=15)
    return {"git": git_info(), "behind": int(behind["out"] or 0), "fetch_ok": fetch["ok"]}


# ─── Health check ───────────────────────────────────────────
@app.get("/healthz")
async def healthz():
    return {"status": "ok", "service": "ibo-ts-panel"}
PYEOF

# ─── Templates ──────────────────────────────────────────────
cat > "$PANEL_DIR/templates/base.html" <<'EOF'
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}IBO-TS Panel{% endblock %}</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
  <style>
    body { font-family: system-ui, -apple-system, "Segoe UI", Tahoma, sans-serif; }
    .mono { font-family: ui-monospace, Menlo, Consolas, monospace; direction: ltr; }
    .card { background: #0f172a; border: 1px solid #1e293b; border-radius: .75rem; }
    .card:hover { border-color: #334155; }
    .stat-ok { color: #34d399; }
    .stat-bad { color: #f87171; }
    .stat-warn { color: #fbbf24; }
    .btn { padding: .5rem 1rem; border-radius: .5rem; font-weight: 600; transition: all .15s; cursor: pointer; }
    .btn:hover { opacity: .9; transform: translateY(-1px); }
    .btn-primary { background: #4f46e5; color: white; }
    .btn-danger { background: #e11d48; color: white; }
    .btn-ghost { background: #1e293b; color: #e2e8f0; }
    .nav-link { padding: .5rem 1rem; border-radius: .5rem; color: #94a3b8; }
    .nav-link:hover, .nav-link.active { background: #1e293b; color: #f8fafc; }
  </style>
</head>
<body class="bg-slate-950 text-slate-200 min-h-screen">
  <header class="border-b border-slate-800 bg-slate-900/60 backdrop-blur sticky top-0 z-50">
    <div class="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
      <div class="flex items-center gap-3">
        <i class="bi bi-shield-lock-fill text-indigo-400 text-xl"></i>
        <span class="font-bold">IBO-TS <span class="text-slate-500 font-normal">Panel</span></span>
      </div>
      <nav class="flex items-center gap-2 text-sm">
        <a href="/" class="nav-link">داشبورد</a>
        <a href="/logout" class="nav-link text-rose-400"><i class="bi bi-box-arrow-left"></i> خروج</a>
      </nav>
    </div>
  </header>
  <main class="max-w-7xl mx-auto px-4 py-6">
    {% block content %}{% endblock %}
  </main>
</body>
</html>
EOF

cat > "$PANEL_DIR/templates/login.html" <<'EOF'
<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ورود به پنل مدیریت IBO-TS</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-200 min-h-screen flex items-center justify-center">
  <form method="post" action="/login" class="bg-slate-900 border border-slate-800 rounded-2xl p-8 w-full max-w-sm shadow-2xl">
    <h1 class="text-xl font-bold mb-6 text-center">ورود به پنل مدیریت</h1>
    {% if error %}<div class="bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm rounded-lg p-3 mb-4">{{ error }}</div>{% endif %}
    <label class="block text-sm mb-1 text-slate-400">نام کاربری</label>
    <input name="username" required class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 mb-4 mono" dir="ltr">
    <label class="block text-sm mb-1 text-slate-400">رمز عبور</label>
    <input name="password" type="password" required class="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 mb-6 mono" dir="ltr">
    <button class="w-full bg-indigo-600 hover:bg-indigo-500 text-white font-bold py-2.5 rounded-lg">ورود</button>
  </form>
</body>
</html>
EOF

cat > "$PANEL_DIR/templates/dashboard.html" <<'EOF'
{% extends "base.html" %}
{% block title %}داشبورد — IBO-TS Panel{% endblock %}
{% block content %}
<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
  <div class="card p-4">
    <div class="text-xs text-slate-500 mb-1">CPU</div>
    <div class="text-2xl font-bold mono">{{ stats.cpu_pct }}%</div>
    <div class="text-xs text-slate-500">{{ stats.cpu_count }} cores · load {{ stats.load }}</div>
  </div>
  <div class="card p-4">
    <div class="text-xs text-slate-500 mb-1">RAM</div>
    <div class="text-2xl font-bold mono">{{ stats.mem_pct }}%</div>
    <div class="text-xs text-slate-500 mono">{{ stats.mem_used_gb }}/{{ stats.mem_total_gb }} GB</div>
  </div>
  <div class="card p-4">
    <div class="text-xs text-slate-500 mb-1">Disk</div>
    <div class="text-2xl font-bold mono {{ 'stat-bad' if stats.disk_pct > 85 else 'stat-ok' }}">{{ stats.disk_pct }}%</div>
    <div class="text-xs text-slate-500 mono">{{ stats.disk_used_gb }}/{{ stats.disk_total_gb }} GB</div>
  </div>
  <div class="card p-4">
    <div class="text-xs text-slate-500 mb-1">Uptime</div>
    <div class="text-2xl font-bold mono">{{ stats.uptime_h }}h</div>
    <div class="text-xs text-slate-500">{{ now }}</div>
  </div>
</div>

<div class="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
  <div class="card p-4">
    <h2 class="font-bold mb-3 flex items-center gap-2"><i class="bi bi-hdd-stack text-indigo-400"></i> سرویس‌ها</h2>
    <table class="w-full text-sm">
      <thead class="text-slate-500 text-xs"><tr><th class="text-right py-1">نام</th><th class="text-right">وضعیت</th><th></th></tr></thead>
      <tbody>
      {% for c in containers %}
        <tr class="border-t border-slate-800">
          <td class="py-2 mono text-xs">{{ c.name }}</td>
          <td class="py-2 text-xs {{ 'stat-ok' if 'Up' in c.status else 'stat-bad' }}">{{ c.status }}</td>
          <td class="py-2">
            <button onclick="svcAction('restart','{{ c.name | replace('ibo-ts-','') }}')" class="text-xs text-indigo-400 hover:text-indigo-300">↻</button>
          </td>
        </tr>
      {% endfor %}
      </tbody>
    </table>
  </div>

  <div class="card p-4">
    <h2 class="font-bold mb-3 flex items-center gap-2"><i class="bi bi-heart-pulse text-emerald-400"></i> سلامت API</h2>
    <div class="space-y-2 text-sm">
      {% for name, h in health.items() %}
      <div class="flex justify-between items-center">
        <span class="mono">{{ name }}</span>
        <span class="{{ 'stat-ok' if h.ok else 'stat-bad' }}">{{ '✓ 200' if h.ok else '✗ ' ~ h.code }}</span>
      </div>
      {% endfor %}
    </div>
    <hr class="border-slate-800 my-3">
    <h2 class="font-bold mb-2 flex items-center gap-2"><i class="bi bi-database text-cyan-400"></i> Database</h2>
    {% if db.exists %}
    <div class="grid grid-cols-2 gap-2 text-sm">
      <div><span class="text-slate-500">Size:</span> <span class="mono">{{ db.size_mb }} MB</span></div>
      <div><span class="text-slate-500">Users:</span> <span class="mono">{{ db.users }}</span></div>
      <div><span class="text-slate-500">Subs:</span> <span class="mono">{{ db.subscriptions }}</span></div>
      <div><span class="text-slate-500">Creds:</span> <span class="mono">{{ db.credentials }}</span></div>
    </div>
    {% else %}<div class="text-rose-400 text-sm">DB not found</div>{% endif %}
    <div class="flex gap-2 mt-3">
      <button onclick="dbAction('backup')" class="btn btn-ghost text-xs"><i class="bi bi-cloud-arrow-down"></i> بکاپ</button>
      <button onclick="dbAction('integrity')" class="btn btn-ghost text-xs"><i class="bi bi-shield-check"></i> بررسی</button>
    </div>
  </div>
</div>

<div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
  <div class="card p-4">
    <h2 class="font-bold mb-3 flex items-center gap-2"><i class="bi bi-github"></i> Git / Deploy</h2>
    <div class="text-sm space-y-1">
      <div><span class="text-slate-500">Branch:</span> <span class="mono">{{ git.branch }}</span></div>
      <div><span class="text-slate-500">Commit:</span> <span class="mono">{{ git.commit }}</span></div>
      <div class="text-xs text-slate-400 truncate">{{ git.subject }}</div>
      <div class="text-xs text-slate-500 mono">{{ git.date }}</div>
    </div>
    <button onclick="deployNow()" class="btn btn-primary text-xs mt-3"><i class="bi bi-arrow-repeat"></i> Deploy latest</button>
  </div>

  <div class="card p-4">
    <h2 class="font-bold mb-3 flex items-center gap-2"><i class="bi bi-archive text-amber-400"></i> آخرین بکاپ‌ها</h2>
    {% if backups %}
    <table class="w-full text-xs">
      {% for b in backups %}
      <tr class="border-t border-slate-800"><td class="py-1 mono">{{ b.name }}</td><td class="mono text-slate-500">{{ b.size_mb }} MB</td><td class="text-slate-500">{{ b.at }}</td></tr>
      {% endfor %}
    </table>
    {% else %}<div class="text-slate-500 text-sm">هیچ بکاپی یافت نشد</div>{% endif %}
  </div>
</div>

<pre id="out" class="mt-4 text-xs bg-slate-900 border border-slate-800 rounded p-3 mono hidden"></pre>

<script>
async function call(url, body) {
  const r = await fetch(url, {method:'POST', headers:{'Content-Type':'application/json'}, body: body?JSON.stringify(body):null});
  const j = await r.json();
  const out = document.getElementById('out');
  out.classList.remove('hidden');
  out.textContent = JSON.stringify(j, null, 2);
  if (url !== '/api/db/integrity') setTimeout(()=>location.reload(), 1500);
}
function svcAction(a, s) { call('/api/service/'+a, {service:s}); }
function dbAction(a) { call('/api/db/'+a); }
function deployNow() { if(confirm('دیپلوی جدید انجام شود؟')) call('/api/deploy'); }
</script>
{% endblock %}
EOF

# ─── Panel Dockerfile ───────────────────────────────────────
cat > "$PANEL_DIR/Dockerfile" <<'EOF'
FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends docker.io git curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN git config --global --add safe.directory /app-root
COPY . .
EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
EOF

# ─── Panel in docker-compose ────────────────────────────────
cat > "$PANEL_DIR/docker-compose.panel.yml" <<'EOF'
services:
  panel:
    build: ./panel
    container_name: ibo-ts-panel
    restart: unless-stopped
    ports: ["8080:8080"]
    environment:
      - PANEL_USER=${PANEL_USER:-admin}
      - PANEL_PASSWORD=${PANEL_PASSWORD:-changeme}
      - PANEL_SECRET=${PANEL_SECRET:-}
      - IBO_BASE_DIR=/app-root
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - /usr/bin/docker:/usr/bin/docker:ro
      - /usr/libexec/docker/cli-plugins:/usr/libexec/docker/cli-plugins:ro
      - .:/app-root
    networks: [ibo-net]
    healthcheck:
      test: ["CMD", "curl", "-fsS", "http://localhost:8080/healthz"]
      interval: 30s
      timeout: 5s
      retries: 3
EOF

# ─── Generate panel credentials ─────────────────────────────
if ! grep -q '^PANEL_PASSWORD=' /opt/ibo-ts/.env 2>/dev/null; then
    PANEL_PASSWORD=$(openssl rand -base64 18 | tr -d '/+=')
    echo "PANEL_USER=admin" >> /opt/ibo-ts/.env
    echo "PANEL_PASSWORD=$PANEL_PASSWORD" >> /opt/ibo-ts/.env
    echo "PANEL_SECRET=$(openssl rand -hex 32)" >> /opt/ibo-ts/.env
    echo "Generated panel credentials: admin / $PANEL_PASSWORD"
fi

# ─── Systemd service ────────────────────────────────────────
cat > /etc/systemd/system/ibo-ts-panel.service <<'EOF'
[Unit]
Description=IBO-TS Management Panel
Requires=docker.service ibo-ts-stack.service
After=docker.service ibo-ts-stack.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/ibo-ts
User=ibo-ts
Group=ibo-ts
EnvironmentFile=-/opt/ibo-ts/.env
ExecStart=/usr/bin/docker compose -f docker-compose.yml -f panel/docker-compose.panel.yml up -d panel
ExecStop=/usr/bin/docker compose -f docker-compose.yml -f panel/docker-compose.panel.yml stop panel
TimeoutStartSec=180
TimeoutStopSec=60

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ibo-ts-panel.service
echo "Created and enabled ibo-ts-panel.service"

echo ""
echo "=== [$(date)] Management Panel Setup COMPLETE ==="
echo "Panel credentials stored in /opt/ibo-ts/.env"
echo "Access: https://monitor.ibo-ts.com (or http://localhost:8080)"