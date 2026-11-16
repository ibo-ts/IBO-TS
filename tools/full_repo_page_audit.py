import os
import glob
import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

# 1. Collect all HTML files across the entire repo
all_html_files = []
for p in repo_root.rglob("*.html"):
    # ignore .venv, node_modules, .git
    parts = p.parts
    if any(skip in parts for skip in [".venv", "node_modules", ".git", "venv"]):
        continue
    all_html_files.append(p)

print(f"Total HTML files discovered in repository: {len(all_html_files)}")

# Categorize into FA and EN
en_files = [p for p in all_html_files if "en" in p.parts]
fa_files = [p for p in all_html_files if "en" not in p.parts]

print(f"  - English (.com) candidate files: {len(en_files)}")
print(f"  - Persian (.ir) candidate files: {len(fa_files)}")

# 2. Check each English file for Persian characters in DOM
print("\n" + "="*80)
print("AUDITING ENGLISH PAGES (.COM) FOR RESIDUAL PERSIAN:")
print("="*80)
untranslated_en = []
fa_regex = re.compile(r'[\u0600-\u06FF]')

for p in en_files:
    c = p.read_text(encoding="utf-8", errors="ignore")
    c_clean = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', c, flags=re.DOTALL | re.IGNORECASE)
    fa_matches = fa_regex.findall(c_clean)
    if fa_matches:
        examples = re.findall(r'([^<>\n]{0,30}[\u0600-\u06FF]+[^<>\n]{0,30})', c_clean)[:3]
        untranslated_en.append((p.relative_to(repo_root), len(fa_matches), examples))

if not untranslated_en:
    print("[SUCCESS] All English pages are 100% pure English! 0 Persian characters in DOM.")
else:
    print(f"[FOUND] {len(untranslated_en)} English files still contain Persian:")
    for path, count, exs in untranslated_en:
        print(f"  * {path}: {count} Persian chars! Examples: {exs}")

# 3. Check for Persian files that don't have an English counterpart
print("\n" + "="*80)
print("CHECKING FOR MISSING ENGLISH PAGES (PERSIAN PAGES WITHOUT .COM EQUIVALENT):")
print("="*80)
missing_counterparts = []
backend_static_fa = repo_root / "backend" / "static"
backend_static_en = repo_root / "backend" / "static" / "en"

for fa_p in backend_static_fa.rglob("*.html"):
    if "en" in fa_p.parts:
        continue
    rel = fa_p.relative_to(backend_static_fa)
    en_equiv = backend_static_en / rel
    if not en_equiv.exists():
        missing_counterparts.append(str(rel))

if not missing_counterparts:
    print("[SUCCESS] Every single Persian page has a 1-to-1 English counterpart in backend/static/en/!")
else:
    print(f"[MISSING] Found {len(missing_counterparts)} pages missing in English directory:")
    for m in missing_counterparts:
        print(f"  * {m}")
