# -*- coding: utf-8 -*-
from pathlib import Path
import re

files = [
    'backend/static/signals.html',
    'backend/static/performance.html',
    'backend/static/dashboard.html',
    'backend/static/index.html'
]

for fname in files:
    txt = Path(fname).read_text(encoding='utf-8', errors='ignore')
    matches = re.findall(r'<[a-zA-Z0-9_\-]+[^>]*(?:class|id)=["\'][^"\']*(?:header|topbar|navbar)[^"\']*["\'][^>]*>', txt)
    print(f"=== {fname} ({len(matches)} matches) ===")
    for m in matches:
        print(" ", m[:140])

