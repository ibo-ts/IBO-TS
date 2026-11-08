import re

with open('backend/static/signals.html', 'r', encoding='utf-8') as f:
    text = f.read()

# Find all style="..." attributes in signals.html
styles = re.findall(r'style="([^"]+)"', text)
print(f"Total inline styles in signals.html: {len(styles)}")
for s in styles:
    if 'background' in s or 'color' in s:
        print("  Inline:", s[:90])
