# -*- coding: utf-8 -*-
"""
IBO-TS Living Ambient Moving Gradient Background Sync
Updates critical inline CSS and mirrors style.css / template.css
across backend/static and pages directories.
"""

import os
import glob
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(ROOT, "backend", "static")
PAGES_DIR = os.path.join(ROOT, "pages")

# Copy the updated style.css and template.css to pages/css and pages/static/css
shutil.copy2(os.path.join(STATIC_DIR, "css", "style.css"), os.path.join(PAGES_DIR, "css", "style.css"))
shutil.copy2(os.path.join(STATIC_DIR, "css", "template.css"), os.path.join(PAGES_DIR, "css", "template.css"))

if os.path.exists(os.path.join(PAGES_DIR, "static", "css")):
    shutil.copy2(os.path.join(STATIC_DIR, "css", "style.css"), os.path.join(PAGES_DIR, "static", "css", "style.css"))
    shutil.copy2(os.path.join(STATIC_DIR, "css", "template.css"), os.path.join(PAGES_DIR, "static", "css", "template.css"))

print("Copied updated style.css and template.css to all mirror destinations.")

OLD_CRITICAL = """<style id="ibo-theme-critical">



  html{background-color:#FFFFFF}



  html[data-theme="light"],html[data-theme="light"] body{background-color:#FFFFFF!important;color:#334155}



  html[data-theme="dark"],html[data-theme="dark"] body{background-color:#0B0E14!important;color:#CBD5E1}



  body{opacity:1;transition:opacity .15s}



  body.ready{opacity:1}



</style>"""

NEW_CRITICAL = """<style id="ibo-theme-critical">
  html{background-color:#F8FAFC}
  @keyframes iboLivingBgFlow{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
  html[data-theme="light"],html[data-theme="light"] body{background:linear-gradient(135deg, #F8FAFC 0%, #EFF6FF 20%, #F5F3FF 40%, #EEF2FF 60%, #ECFDF5 80%, #F8FAFC 100%) fixed !important;background-size:300% 300%!important;animation:iboLivingBgFlow 18s ease-in-out infinite!important;color:#334155}
  html[data-theme="dark"],html[data-theme="dark"] body{background:linear-gradient(135deg, #07090E 0%, #0F172A 25%, #111827 50%, #0D1527 75%, #07090E 100%) fixed !important;background-size:300% 300%!important;animation:iboLivingBgFlow 18s ease-in-out infinite!important;color:#CBD5E1}
  body{opacity:1;transition:opacity .15s}
  body.ready{opacity:1}
</style>"""

# Also handle single-spaced variant
OLD_CRITICAL_COMPACT = """<style id="ibo-theme-critical">
  html{background-color:#FFFFFF}
  html[data-theme="light"],html[data-theme="light"] body{background-color:#FFFFFF!important;color:#334155}
  html[data-theme="dark"],html[data-theme="dark"] body{background-color:#0B0E14!important;color:#CBD5E1}
  body{opacity:1;transition:opacity .15s}
  body.ready{opacity:1}
</style>"""

all_html = glob.glob(os.path.join(STATIC_DIR, "**", "*.html"), recursive=True) + \
           glob.glob(os.path.join(PAGES_DIR, "**", "*.html"), recursive=True)

updated_count = 0
for hpath in set(all_html):
    with open(hpath, "r", encoding="utf-8", errors="ignore") as fp:
        c = fp.read()
    
    modified = False
    if OLD_CRITICAL in c:
        c = c.replace(OLD_CRITICAL, NEW_CRITICAL)
        modified = True
    elif OLD_CRITICAL_COMPACT in c:
        c = c.replace(OLD_CRITICAL_COMPACT, NEW_CRITICAL)
        modified = True
    
    if modified:
        with open(hpath, "w", encoding="utf-8") as fp:
            fp.write(c)
        updated_count += 1

print(f"Updated {updated_count} HTML files with animated living gradient critical style.")

