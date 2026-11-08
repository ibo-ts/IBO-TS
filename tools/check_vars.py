import re

with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
    c = f.read()

for m in re.finditer(r'(:root|\[data-theme=["\']?dark["\']?\])\s*\{([^}]+)\}', c):
    print(f"=== {m.group(1)} ===")
    for line in m.group(2).strip().split(';'):
        if line.strip() and '--' in line:
            print(f"  {line.strip()};")

with open('backend/static/css/template.css', 'r', encoding='utf-8') as f:
    c = f.read()

for m in re.finditer(r'(:root|\[data-theme=["\']?dark["\']?\])\s*\{([^}]+)\}', c):
    print(f"=== template.css: {m.group(1)} ===")
    for line in m.group(2).strip().split(';'):
        if line.strip() and '--' in line:
            print(f"  {line.strip()};")
