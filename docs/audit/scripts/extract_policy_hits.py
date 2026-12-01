# -*- coding: utf-8 -*-
"""Extract compliance-relevant snippets from saved store-policy evidence."""
import os, re, sys

D = os.path.join(os.path.dirname(__file__), '..', 'evidence', 'store-policies')
KW = [
    'ارز دیجیتال', 'رمزارز', 'رمز ارز', 'کریپتو', 'سیگنال', 'معاملات', 'سرمایه',
    'مالی', 'بورس', 'مشاوره', 'قمار', 'شرط', 'پرداخت', 'درون‌برنامه', 'درون برنامه',
    'webview', 'وب‌ویو', 'وب ویو', 'افیلیت', 'همکاری در فروش', 'بازاریابی', 'مجوز',
]

def main():
    out = []
    for f in sorted(os.listdir(D)):
        if not f.endswith('.md'):
            continue
        t = open(os.path.join(D, f), encoding='utf-8').read()
        rows = []
        seen = set()
        for k in KW:
            for m in re.finditer(re.escape(k), t):
                s = max(0, m.start() - 100)
                e = min(len(t), m.end() + 160)
                snip = re.sub(r'\s+', ' ', t[s:e]).strip()
                key = (k, snip[:60])
                if key in seen:
                    continue
                seen.add(key)
                rows.append((k, snip))
                break
        if rows:
            out.append('=' * 30 + ' ' + f)
            for k, s in rows:
                out.append('  [%s] ...%s...' % (k, s))
    text = '\n'.join(out)
    print(text)
    with open(os.path.join(D, '_hits.md'), 'w', encoding='utf-8') as fh:
        fh.write(text)

if __name__ == '__main__':
    main()
