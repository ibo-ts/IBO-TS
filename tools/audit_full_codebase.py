import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "backend" / "static"
JS_DIR = STATIC_DIR / "js"

sys.path.insert(0, str(ROOT / "backend"))
os.environ["AUTH_SECRET_KEY"] = "audit_secret_key_12345678901234567890"
os.environ["VAULT_MASTER_KEY"] = "audit_vault_master_key_123456789012"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

from api.app import app

api_routes = set()
for r in app.routes:
    if hasattr(r, 'original_router'):
        prefix = getattr(r.include_context, 'prefix', '') if hasattr(r, 'include_context') else ''
        for sub in getattr(r.original_router, 'routes', []):
            p = getattr(sub, 'path', '')
            api_routes.add(prefix + p)
    elif hasattr(r, 'path'):
        api_routes.add(r.path)

print(f"Total verified routes: {len(api_routes)}")

# Scan frontend files
frontend_files = list(JS_DIR.glob("*.js")) + list(STATIC_DIR.glob("*.html"))

endpoint_calls = []
for f in frontend_files:
    text = f.read_text(encoding="utf-8", errors="ignore")
    # match quotes with /api/
    found = re.findall(r'[\'\"`](/api/v1/[^\'\"`\s\?\#\)]+)', text)
    for u in found:
        endpoint_calls.append((f.name, u))

missing = []
for source, url in endpoint_calls:
    # Match against api_routes with params
    matched = False
    for br in api_routes:
        pattern = "^" + re.sub(r'\{[^}]+\}', '[^/]+', br) + "$"
        if re.match(pattern, url):
            matched = True
            break
    if not matched:
        missing.append((source, url))

print(f"\nREAL Missing/Mismatched Backend Endpoints called by Frontend: {len(set(missing))}")
for s, u in sorted(set(missing)):
    print(f"  {s} -> {u}")
