import os
import re
from pathlib import Path

backend_dir = Path("backend")
static_dir = backend_dir / "static"

# 1. Check all HTML files
html_files = {f.name for f in static_dir.glob("*.html")}
html_subfiles = {str(f.relative_to(static_dir)).replace("\\", "/") for f in static_dir.rglob("*.html")}

# 2. Check registered static routes in app.py
from api.app import _STATIC_PAGES

print("=== CHECKING STATIC PAGES IN app.py ===")
missing_static = []
for route, filename in _STATIC_PAGES.items():
    p = static_dir / filename
    if not p.exists():
        missing_static.append((route, filename))
print(f"Missing static files for registered routes: {missing_static}")

# 3. Check all links in template.js
tpl_path = static_dir / "js" / "template.js"
tpl_text = tpl_path.read_text(encoding="utf-8")
links = set(re.findall(r"href:\s*['\"]([^'\"]+)['\"]", tpl_text))
print(f"\n=== CHECKING {len(links)} LINKS IN template.js ===")
dead_links = []
for link in sorted(links):
    if link.startswith("http") or link.startswith("#") or link == "/":
        continue
    clean_route = link.split("?")[0].split("#")[0]
    # Check if route is in _STATIC_PAGES or matches an html file
    matched = clean_route in _STATIC_PAGES or f"{clean_route.lstrip('/')}.html" in html_subfiles or clean_route.lstrip('/') in html_subfiles
    if not matched:
        dead_links.append(link)

print("Dead links found in template.js:", dead_links)

# 4. Check for uncommitted or modified files
print("\n=== SYSTEM HEALTH SUMMARY ===")
print(f"Total HTML templates: {len(html_subfiles)}")

print("\n=== ENVIRONMENT & SECRETS AUDIT ===")
backend_env = Path("backend/.env")
if backend_env.exists():
    lines = backend_env.read_text(encoding="utf-8").splitlines()
    for l in lines:
        if "=" in l and not l.strip().startswith("#"):
            k, v = l.strip().split("=", 1)
            v = v.strip().strip("'\"")
            if any(term in k for term in ["SECRET", "KEY", "PASSWORD", "SMTP", "GOOGLE", "TOKEN"]):
                status = "EMPTY / UNSET" if not v else f"CONFIGURED ({len(v)} chars)"
                print(f"  {k}: {status}")
else:
    print("  backend/.env does not exist!")
