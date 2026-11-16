import glob
import re
import json

fa_regex = re.compile(r'[\u0600-\u06FF]+')
en_pages = glob.glob('backend/static/en/**/*.html', recursive=True)
all_fa_segments = set()

for p in en_pages:
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        c = f.read()
    c_clean = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', c, flags=re.DOTALL | re.IGNORECASE)
    
    # 1. Text inside tags
    for tag_text in re.findall(r'>([^<]+)<', c_clean):
        t = tag_text.strip()
        if t and fa_regex.search(t):
            all_fa_segments.add(t)
            
    # 2. Attributes
    for attr_match in re.finditer(r'(?:placeholder|aria-label|alt|title)=(["\'])(.*?)\1', c_clean):
        v = attr_match.group(2).strip()
        if v and fa_regex.search(v):
            all_fa_segments.add(v)

print(f"Total unique Persian segments remaining in EN pages: {len(all_fa_segments)}")

with open('remaining_fa.json', 'w', encoding='utf-8') as out:
    json.dump(sorted(list(all_fa_segments)), out, ensure_ascii=False, indent=2)

print("Saved to remaining_fa.json")

