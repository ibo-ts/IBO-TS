# -*- coding: utf-8 -*-
"""Remove duplicate /features/* URLs that all render the same Features view."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DUPES = ['/features/ai-analysis', '/features/risk-management', '/features/signals',
         '/features/trading-bot', '/features/exchange-integration']
for base in ('backend/static', 'pages'):
    for name in ('sitemap.xml', 'sitemap.ir.xml'):
        p = os.path.join(ROOT, base, name)
        t = open(p, encoding='utf-8').read()
        before = t
        for d in DUPES:
            t = re.sub(r'\s*<url>\s*<loc>[^<]*' + re.escape(d) + r'</loc>.*?</url>', '', t, flags=re.S)
        if t != before:
            open(p, 'w', encoding='utf-8').write(t)
        print(os.path.relpath(p, ROOT), 'urls', len(re.findall(r'<loc>', t)))
