import glob
import re
import json

fa_regex = re.compile(r'[\u0600-\u06FF]+')
pages = glob.glob('backend/static/en/**/*.html', recursive=True)
all_script_fa = {}

for p in pages:
    c = open(p, 'r', encoding='utf-8', errors='ignore').read()
    found = []
    for s in re.finditer(r'<script[^>]*>(.*?)</script>', c, flags=re.DOTALL | re.IGNORECASE):
        body = s.group(1)
        # Look for string literals containing Persian
        for m in re.finditer(r'(["\'])(.*?)\1', body):
            val = m.group(2)
            if fa_regex.search(val) and len(val) < 200:
                found.append(val.strip())
    if found:
        all_script_fa[p] = list(set(found))

print(f"Pages with Persian in scripts: {len(all_script_fa)}")
with open('script_fa_literals.json', 'w', encoding='utf-8') as out:
    json.dump(all_script_fa, out, ensure_ascii=False, indent=2)
print("Saved to script_fa_literals.json")
