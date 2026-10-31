import os
import re
from pathlib import Path

STATIC_DIR = Path(r"c:\Users\Administrator\Downloads\IBO-TS\backend\static")

html_files = sorted(list(STATIC_DIR.glob("*.html")) + list(STATIC_DIR.glob("*/*.html")))

print(f"Auditing {len(html_files)} HTML files in {STATIC_DIR}...\n")

issues = []

for hf in html_files:
    rel_path = hf.relative_to(STATIC_DIR)
    content = hf.read_text(encoding="utf-8", errors="ignore")
    
    # 1. Assets
    srcs = re.findall(r'(?:src|href)=["\']([^"\']+)["\']', content)
    for s in srcs:
        clean_s = s.split('?')[0].split('#')[0]
        if clean_s.startswith("/static/"):
            asset_path = STATIC_DIR / clean_s[len("/static/"):]
            if not asset_path.exists():
                issues.append((str(rel_path), "Broken Asset", f"Missing file: {s}"))
        elif clean_s.startswith("assets/"):
            asset_path = STATIC_DIR / clean_s
            if not asset_path.exists():
                issues.append((str(rel_path), "Broken Asset", f"Missing relative asset: {s}"))
                
    # 2. Check for suspicious literal "undefined" in HTML (not inside script tags if possible)
    # Check lines with 'undefined'
    for line_num, line in enumerate(content.splitlines(), 1):
        if 'undefined' in line.lower():
            issues.append((str(rel_path), "Literal 'undefined'", f"Line {line_num}: {line.strip()[:100]}"))

    # 3. Check for hardcoded fixed width without max-width
    for line_num, line in enumerate(content.splitlines(), 1):
        # find style="... width: 800px ... " where max-width is missing
        m = re.search(r'style=["\'][^"\']*\bwidth:\s*([4-9]\d\d|\d{4,})px(?![^"\']*max-width)', line, re.IGNORECASE)
        if m:
            issues.append((str(rel_path), "Mobile Overflow Risk", f"Line {line_num}: inline width={m.group(1)}px without max-width"))

print("=== FOUND ISSUES IN HTML FILES ===")
for path, cat, desc in issues:
    print(f"[{cat}] {path} -> {desc}")

print("\nTotal issues found:", len(issues))
