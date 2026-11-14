# -*- coding: utf-8 -*-
import re
from pathlib import Path

index_path = Path("backend/static/index.html")
style_path = Path("backend/static/css/style.css")
template_path = Path("backend/static/css/template.css")

index_txt = index_path.read_text(encoding="utf-8", errors="ignore")
style_txt = style_path.read_text(encoding="utf-8", errors="ignore")
template_txt = template_path.read_text(encoding="utf-8", errors="ignore")

print("=== 1. Check <header> in index.html ===")
headers = re.findall(r'<header[^>]*>', index_txt)
print(f"Headers count in index.html: {len(headers)}")
for h in headers:
    print(" ", h)

print("\n=== 2. Check brand-text-block in index.html ===")
m = re.search(r'<div class="brand-text-block">.*?</div>', index_txt, re.DOTALL)
if m:
    print(m.group(0))

print("\n=== 3. Check brand text rules in CSS ===")
for name, txt in [("style.css", style_txt), ("template.css", template_txt)]:
    print(f"--- {name} ---")
    matches = re.findall(r'(\.[a-zA-Z0-9_\-]*brand-(?:name|sub|wrapper|text-block)[^{]*\{[^}]*\})', txt)
    for m in matches:
        print(" ", m.replace("\n", " ").strip())

print("\n=== 4. Check why gradient might not be visible ===")
# Check background on major containers
containers = ['html', 'body', '#appMain', '.site-header', '.hero-section', '.section', 'main', '.container', '.page-wrapper', '.layout-wrapper']
for c in containers:
    m = re.findall(rf'({re.escape(c)}\s*\{{[^}}]*\}})', style_txt)
    for rule in m:
        if 'background' in rule:
            print(f"style.css [{c}]:", rule.replace("\n", " ").strip()[:150])
    m2 = re.findall(rf'({re.escape(c)}\s*\{{[^}}]*\}})', template_txt)
    for rule in m2:
        if 'background' in rule:
            print(f"template.css [{c}]:", rule.replace("\n", " ").strip()[:150])

print("\n=== 5. Check APK header duplication ===")
# Check if template.js injects another header or if APK body has special class
if 'siteHeader' in index_txt:
    print("index.html has id='siteHeader'")
if 'site-header' in index_txt:
    print("index.html has class 'site-header'")

# Check template.js
tpl_js = Path("backend/static/js/template.js").read_text(encoding="utf-8", errors="ignore")
if 'siteHeader' in tpl_js:
    print("template.js references siteHeader")
if 'document.body.insertBefore(h,' in tpl_js:
    print("template.js inserts header into body!")

