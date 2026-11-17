import os
import re

dirs = ["backend/static", "pages", "pages/static"]

replacements = [
    (r'\(Whale-flow\)\s*به‌صورت', 'به‌صورت'),
    (r'\(LONG/SHORT\)\s*،', 'خرید یا فروش،'),
    (r'هشدار صوتی زنده\s*\(\s*Chime Alert\s*\)', 'هشدار صوتی زنده لحظه‌ای'),
]

for d in dirs:
    if not os.path.exists(d):
        continue
    for fname in ["features.html", "settings.html"]:
        fpath = os.path.join(d, fname)
        if not os.path.exists(fpath):
            continue
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        orig = content
        for pat, repl in replacements:
            content = re.sub(pat, repl, content)
        if content != orig:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Updated {fpath}")

