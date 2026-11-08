import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "backend" / "static"

patterns = [
    re.compile(r'style="[^"]*?(?:background|background-color)\s*:\s*(?:#fff|#ffffff|white|#f8fafc|#f1f5f9|#f8f9fa|#fafafa|#f5f5f5|rgba?\(\s*255\s*,\s*255\s*,\s*255)[^"]*?"', re.IGNORECASE),
]

for html_file in sorted(STATIC_DIR.glob("*.html")):
    content = html_file.read_text(encoding="utf-8")
    lines = content.splitlines()
    file_findings = []
    for line_idx, line in enumerate(lines, 1):
        for pat in patterns:
            for match in pat.finditer(line):
                # Check if it uses CSS variable fallback or pure hardcoded
                matched_str = match.group(0)
                if "var(" not in matched_str or ", #fff" in matched_str or ", white" in matched_str:
                    file_findings.append((line_idx, matched_str.strip()))
    if file_findings:
        print(f"\n=== {html_file.name} ({len(file_findings)} findings) ===")
        for lno, text in file_findings[:15]:
            print(f"  L{lno}: {text}")
        if len(file_findings) > 15:
            print(f"  ... and {len(file_findings) - 15} more")

# Check JS files
JS_DIR = STATIC_DIR / "js"
for js_file in sorted(JS_DIR.glob("*.js")):
    content = js_file.read_text(encoding="utf-8")
    lines = content.splitlines()
    file_findings = []
    for line_idx, line in enumerate(lines, 1):
        for pat in patterns:
            for match in pat.finditer(line):
                matched_str = match.group(0)
                file_findings.append((line_idx, matched_str.strip()))
    if file_findings:
        print(f"\n=== {js_file.name} ({len(file_findings)} findings) ===")
        for lno, text in file_findings:
            print(f"  L{lno}: {text}")
