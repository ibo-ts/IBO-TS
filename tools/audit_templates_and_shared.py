import glob
import re
import os
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

# 1. Collect all template and JS files injected into frontend
js_files = [
    repo_root / "backend" / "static" / "js" / "template.js",
    repo_root / "backend" / "static" / "template.js",
    repo_root / "pages" / "js" / "template.js",
    repo_root / "pages" / "template.js",
    repo_root / "backend" / "static" / "js" / "app.js",
    repo_root / "backend" / "static" / "js" / "purchase.js"
]

print("=== CHECKING GLOBAL TEMPLATES & SHARED SCRIPTS ===")
fa_regex = re.compile(r'[\u0600-\u06FF]+')

for jf in js_files:
    if jf.exists():
        content = jf.read_text(encoding="utf-8", errors="ignore")
        # Check if template has multi-domain / language branching
        has_lang_check = any(term in content for term in ["ibo-ts.com", "dir==='ltr'", "lang === 'en'", "isEn", "isEnglish"])
        fa_strings = fa_regex.findall(content)
        print(f"File: {jf.relative_to(repo_root)}")
        print(f"  - Size: {len(content)} bytes")
        print(f"  - Has English/Multi-Domain detection: {has_lang_check}")
        print(f"  - Persian character sequences: {len(fa_strings)}")
        if not has_lang_check and len(fa_strings) > 0:
            print(f"  [ALERT] Template injects Persian universally without checking domain!")
            # show examples
            matches = re.findall(r'([\'"][^\'"\n]{0,30}[\u0600-\u06FF]+[^\'"\n]{0,30}[\'"])', content)
            print(f"  Examples: {matches[:5]}")
