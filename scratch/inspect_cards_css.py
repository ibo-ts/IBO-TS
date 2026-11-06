import re

with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's see what style.css sets for cards in general
print('--- Looking for card backgrounds ---')
for block in text.split('}'):
    if any(k in block.lower() for k in ['.kpi-card', '.feature-card', '.about-badge-item', '.download-card', '.plan-card', '.review-card', '.step-card', '.metric-card']):
        lines = [l.strip() for l in block.split('\n') if l.strip()]
        for l in lines:
            if 'background' in l:
                print(lines[0], '-->', l)

