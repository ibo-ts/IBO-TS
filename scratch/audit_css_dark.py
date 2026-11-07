import re

with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
    text = f.read()

# Find all selectors that set background to something light
matches = re.findall(r'([^{\n]+)\{([^}]+)\}', text)
print(f'Total rules: {len(matches)}')

light_candidates = []
for sel, body in matches:
    sel_clean = sel.strip()
    if 'background' in body:
        b_lower = body.lower()
        if any(c in b_lower for c in ['#ffffff', '#fff', 'white', '#f8fafc', '#f9fafb', '#f1f5f9', '#eff6ff', '#fffbeb']):
            if not sel_clean.startswith('[data-theme='):
                light_candidates.append((sel_clean, body.strip()))

print(f'Found {len(light_candidates)} rules with light backgrounds')
for sel, body in light_candidates:
    # Check if sel has a dark override in the file
    first_sel = sel.split(',')[0].strip()
    has_dark = f'[data-theme="dark"] {first_sel}' in text or f'[data-theme="dark"]{first_sel}' in text or f'[data-theme="dark"]' in text and first_sel in text[text.find('[data-theme="dark"]'):]
    print(f"{'HAS_DARK' if has_dark else 'MISSING_DARK'}: {sel}")

