import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
template_path = repo_root / "backend" / "static" / "js" / "template.js"
c = template_path.read_text(encoding="utf-8")

# Let's inspect all strings containing Persian in template.js
matches = re.finditer(r'(["\'])(.*?[\u0600-\u06FF].*?)\1', c)
leaks = []
for m in matches:
    val = m.group(2)
    # check context
    start = max(0, m.start() - 10)
    prefix = c[start:m.start()]
    is_in_t = 't(' in prefix or 't (' in prefix
    if not is_in_t:
        leaks.append(val)

print(f"Total Persian string literals: {len(list(re.finditer(r'[\u0600-\u06FF]+', c)))}")
print(f"Found {len(leaks)} Persian strings NOT directly inside t('fa', 'en') in template.js:")
for l in leaks[:25]:
    print("  *", repr(l))
