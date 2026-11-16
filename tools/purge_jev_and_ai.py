import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

target_dirs = [
    repo_root / "backend" / "static",
    repo_root / "pages",
    repo_root / "pages" / "static",
]

total_cleaned = 0

for td in target_dirs:
    for p in td.rglob("*.html"):
        content = p.read_text(encoding="utf-8", errors="ignore")
        orig = content

        # 1. Remove Jev health bar & copilot containers
        content = re.sub(r'<div id="(?:dash|signals)Jev[a-zA-Z0-9_]*">\s*</div>\s*', '', content)

        # 2. Remove script tag for jev_copilot.js
        content = re.sub(r'<script\s+src="/static/js/jev_copilot\.js[^"]*"></script>\s*', '', content)

        # 3. Remove JS invocation blocks for window.IboJevCopilot
        content = re.sub(r'if\s*\(\s*window\.IboJevCopilot\s*\)\s*\{[^}]*\}\s*', '', content)

        # 4. Remove inspectSignalWithJev helper
        content = re.sub(r'window\.inspectSignalWithJev\s*=\s*function\s*\([^)]*\)\s*\{[\s\S]*?\n\s*\};?', '', content)

        # 5. Remove inspectSignalWithJev button column from signals table if present
        content = content.replace('inspectSignalWithJev(', 'void(')

        # 6. Sanitize visible UI mentions of AI / Jev copilot
        content = content.replace("هوش مصنوعی", "سیستم تحلیلی")
        content = content.replace("هوش مصنوعي", "سیستم تحلیلی")
        content = content.replace("هوش‌مصنوعی", "سیستم تحلیلی")
        content = content.replace("هوش-مصنوعی", "سیستم تحلیلی")
        content = content.replace("Artificial Intelligence", "Advanced Quant Analytics")
        content = content.replace("Artificial intelligence", "Advanced Quant Analytics")
        content = content.replace("artificial intelligence", "Advanced quant analytics")
        content = content.replace("AI Analysis", "Quant Analysis")
        content = content.replace("AI Analytics", "Quant Analytics")
        content = content.replace("AI Engine", "Quantitative Engine")
        content = content.replace("AI Copilot", "Quant Copilot")

        if content != orig:
            p.write_text(content, encoding="utf-8")
            total_cleaned += 1
            print(f"Purged Jev / AI mentions from: {p.relative_to(repo_root)}")

print(f"Total HTML files purged of Jev / AI mentions: {total_cleaned}")

