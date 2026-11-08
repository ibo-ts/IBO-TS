import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS_DIR = ROOT / "backend" / "static" / "js"

light_patterns = [
    (r'background:\s*#fff(fff)?\b', 'Hardcoded #fff background'),
    (r'background:\s*white\b', 'Hardcoded white background'),
    (r'background-color:\s*#fff(fff)?\b', 'Hardcoded #fff background-color'),
    (r'background:\s*#f[89a-f][0-9a-f]{4}\b', 'Hardcoded light grey background'),
    (r'color:\s*#0[fF]172[aA]\b', 'Hardcoded dark text #0F172A'),
    (r'color:\s*#1[eE]293[bB]\b', 'Hardcoded dark text #1E293B'),
    (r'color:\s*#333333\b', 'Hardcoded dark text #333333'),
    (r'color:\s*#000(000)?\b', 'Hardcoded black text #000'),
]

for js_file in sorted(JS_DIR.glob("*.js")):
    content = js_file.read_text(encoding="utf-8")
    findings = []
    for pattern, label in light_patterns:
        matches = re.findall(pattern, content, re.IGNORECASE)
        if matches:
            findings.append(f"{label}: {len(matches)}")
    if findings:
        print(f"[{js_file.name}] -> {', '.join(findings)}")

