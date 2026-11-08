import re

with open('backend/static/css/template.css', 'r', encoding='utf-8') as f:
    content = f.read()

dark_selectors = set()
for m in re.finditer(r'\[data-theme=["\']?dark["\']?\]([^{]+)\{([^}]+)\}', content):
    for part in m.group(1).split(','):
        part = part.strip()
        base = re.split(r'[:\s]', part)[0]
        if base:
            dark_selectors.add(base)

print(f"Total dark base selectors in template.css: {len(dark_selectors)}")

light_keywords = ['#fff', 'white', '#f8fafc', '#f1f5f9', '#f3f4f6', '#ffffff']

candidates = []
for m in re.finditer(r'([^{}]+)\{([^{}]+)\}', content):
    sel = m.group(1).strip()
    body = m.group(2).strip()
    if 'data-theme' in sel or '@' in sel:
        continue
    bg_m = re.search(r'background(-color)?\s*:\s*([^;]+)', body)
    if bg_m:
        bg_val = bg_m.group(2).strip()
        if any(kw in bg_val.lower() for kw in light_keywords) and 'var(' not in bg_val:
            for part in sel.split(','):
                p = part.strip()
                base = re.split(r'[:\s]', p)[0]
                if base not in dark_selectors:
                    candidates.append((p, bg_val))

print(f"\nPotential light rules in template.css without dark match: {len(candidates)}")
for p, bg in candidates:
    print(f"  {p}  -->  {bg}")
