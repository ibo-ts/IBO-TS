import os
import re
from pathlib import Path

static_dir = Path(r"backend/static")
all_html = list(static_dir.glob("**/*.html"))

broken_assets = set()
hardcoded_apis = []

for html_file in all_html:
    txt = html_file.read_text(encoding="utf-8", errors="ignore")
    # match /static/...
    matches = re.findall(r'(?:src|href)=["\'](/static/[^"\'?#\s]+)', txt)
    for link in matches:
        rel = link.lstrip("/")
        target = Path("backend") / rel
        if not target.exists():
            broken_assets.add((str(html_file.relative_to(static_dir)), link))

    if "localhost:8000" in txt or "127.0.0.1:8000" in txt:
        hardcoded_apis.append((str(html_file.relative_to(static_dir)), "legacy 8000 port found"))

print(f"Total HTML files checked: {len(all_html)}")
print(f"Broken static references: {len(broken_assets)}")
for f, l in sorted(broken_assets):
    print(f"  [{f}] -> missing {l}")

if hardcoded_apis:
    print("Hardcoded legacy ports:")
    for f, msg in hardcoded_apis:
        print(f"  [{f}] -> {msg}")
