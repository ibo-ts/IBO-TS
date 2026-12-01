# -*- coding: utf-8 -*-
"""Static UI/UX consistency scan of IBO-TS frontend sources + deployed shell."""
import os, re, json, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC = os.path.join(ROOT, 'frontend', 'src')
STATIC = os.path.join(ROOT, 'backend', 'static')

def walk(base, exts):
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if d not in ('node_modules', 'dist', '.git')]
        for f in fn:
            if os.path.splitext(f)[1].lower() in exts:
                yield os.path.join(dp, f)

def read(p):
    try:
        return open(p, encoding='utf-8', errors='ignore').read()
    except Exception:
        return ''

texts = {}
for base in (SRC, STATIC):
    for p in walk(base, {'.tsx', '.ts', '.css', '.js', '.html'}):
        rel = os.path.relpath(p, ROOT).replace('\\', '/')
        texts[rel] = read(p)

print('files scanned:', len(texts))

# 1) Design tokens / CSS variables
vars_def = collections.Counter()
vars_use = collections.Counter()
for rel, t in texts.items():
    for m in re.finditer(r'(--[a-zA-Z0-9_-]+)\s*:', t):
        vars_def[m.group(1)] += 1
    for m in re.finditer(r'var\(\s*(--[a-zA-Z0-9_-]+)', t):
        vars_use[m.group(1)] += 1
print('\nCSS variables defined (top 30):', vars_def.most_common(30))
print('CSS vars used but never defined:', sorted(set(vars_use) - set(vars_def))[:50])
print('CSS vars defined but never used:', sorted(set(vars_def) - set(vars_use))[:50])

# 2) Fonts
fonts = collections.Counter()
for rel, t in texts.items():
    for m in re.finditer(r'font-family\s*:\s*([^;}\n]+)', t):
        fonts[m.group(1).strip()[:80]] += 1
print('\nfont-family declarations:', fonts.most_common(20))

# 3) Breakpoints
bps = collections.Counter()
for rel, t in texts.items():
    for m in re.finditer(r'@media[^{]*?(\d{3,4})\s*px', t):
        bps[m.group(1)] += 1
print('\nmedia query breakpoints:', sorted(bps.items(), key=lambda x: int(x[0])))

# 4) Radii and hardcoded colors
radii = collections.Counter()
colors = collections.Counter()
for rel, t in texts.items():
    for m in re.finditer(r'border-radius\s*:\s*([^;}\n]+)', t):
        radii[m.group(1).strip()[:30]] += 1
    for m in re.finditer(r'#[0-9a-fA-F]{6}\b', t):
        colors[m.group(0).lower()] += 1
print('\nborder-radius values:', radii.most_common(20))
print('unique hardcoded hex colors:', len(colors), 'top:', colors.most_common(15))

# 5) RTL / logical properties
rtl = collections.Counter()
for rel, t in texts.items():
    for pat in ['margin-left', 'margin-right', 'padding-left', 'padding-right', 'left:', 'right:',
                'margin-inline', 'padding-inline', 'dir="rtl"', 'direction:rtl', 'logical']:
        n = t.count(pat)
        if n:
            rtl[pat] += n
print('\ndirectional CSS usage:', dict(rtl))

# 6) Accessibility quick signals
a11y = {}
for rel, t in texts.items():
    if not rel.endswith('.tsx'):
        continue
    onClick_div = len(re.findall(r'<div[^>]*\bonClick=', t))
    buttons = len(re.findall(r'<button', t))
    img_no_alt = len(re.findall(r'<img(?![^>]*\balt=)', t))
    aria = len(re.findall(r'aria-[a-z]+=', t))
    a11y[rel] = (onClick_div, buttons, img_no_alt, aria)
print('\nTSX files with div+onClick / img-without-alt:', sum(1 for v in a11y.values() if v[0] or v[2]),
      'of', len(a11y))
for k, v in sorted(a11y.items(), key=lambda x: -(x[1][0] + x[1][2]))[:15]:
    print('  ', k, 'divClick=%d buttons=%d imgNoAlt=%d aria=%d' % v)

# 7) Hardcoded KPI / marketing numbers
num_pat = re.compile(r'(?<![\w])(\+?\d{1,3}(?:[,\d]*\d)?(?:\.\d+)?%?)')
kpi_hits = []
for rel, t in texts.items():
    for line in t.splitlines():
        if re.search(r'45,?403|94\.2|12\.82|1400|81\.1|5361', line):
            kpi_hits.append((rel, line.strip()[:150]))
print('\nhardcoded KPI-like literals:', len(kpi_hits))
for k, v in kpi_hits[:25]:
    print('  ', k, '::', v)

# 8) Duplicate static trees
for a in ('backend/static', 'pages'):
    files = [os.path.relpath(p, os.path.join(ROOT, a)).replace('\\', '/')
             for p in walk(os.path.join(ROOT, a), {'.html', '.js', '.css', '.json', '.png', '.svg'})]
    print('\n', a, 'files:', len(files))

print('\nDone.')
