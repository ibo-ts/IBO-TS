import re

with open('backend/static/dashboard.html', 'r', encoding='utf-8') as f:
    text = f.read()

styles = re.findall(r'style="([^"]+)"', text)
print(f"Total inline styles in dashboard.html: {len(styles)}")
for s in styles:
    if 'background' in s or 'color' in s:
        # check if it has hardcoded light colors
        if any(c in s.lower() for c in ['#fff', 'white', '#f8fafc', '#f1f5f9', '#0f172a']):
            print("  Hardcoded light:", s[:100])
