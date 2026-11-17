import os
import re

dirs = ["backend/static/en", "pages/en", "pages/static/en"]

for d in dirs:
    if not os.path.exists(d):
        continue
    for fname in sorted(os.listdir(d)):
        if not fname.endswith('.html'):
            continue
        fpath = os.path.join(d, fname)
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Clean scripts and styles to inspect visible strings
        clean = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', content, flags=re.DOTALL)
        # Find all (xxx)
        parens = re.findall(r'(\b[^\(\)\n\r<]{0,40}\([^\)\n\r<]+\)[^\(\)\n\r<]{0,40})', clean)
        if parens:
            for p in parens:
                if any(x in p for x in ['px', 'rem', 'rgb', 'var(', 'calc(']):
                    continue
                # check if contains Persian
                if re.search(r'[\u0600-\u06FF]', p):
                    print(f"=== {fpath} ===")
                    print("   ", p.strip())

