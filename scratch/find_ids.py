with open('backend/static/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'id=["\']([^"\']*(?:pnl|profit|metric|stat|cumul|total|hero)[^"\']*)["\']', text, re.I)
print('IDs found:', sorted(set(matches)))

