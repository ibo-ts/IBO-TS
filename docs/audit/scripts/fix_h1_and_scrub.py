# -*- coding: utf-8 -*-
"""Fix duplicate h1 injection and empty h1 leftovers under APK UA."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SHELLS = [os.path.join(ROOT, 'frontend', 'index.html'),
          os.path.join(ROOT, 'backend', 'static', 'index.html'),
          os.path.join(ROOT, 'pages', 'index.html')]
OLD_H1 = "          if (!main || main.querySelector('h1')) return;"
NEW_H1 = "          if (!main || document.querySelectorAll('h1').length) return;"
OLD_SCRUB = "              if (!cleaned) { el.remove(); } else { el.textContent = cleaned; }"
NEW_SCRUB = ("              if (!cleaned) { el.remove(); } else { el.textContent = cleaned; }\n"
             "            } else if (el.tagName === 'H1' && !has(el.textContent) && !el.children.length) {\n"
             "              el.remove();")
for p in SHELLS:
    t = open(p, encoding='utf-8').read()
    t2 = t.replace(OLD_H1, NEW_H1).replace(OLD_SCRUB, NEW_SCRUB)
    if t2 != t:
        open(p, 'w', encoding='utf-8').write(t2)
    print(os.path.relpath(p, ROOT), 'changed', t2 != t)
