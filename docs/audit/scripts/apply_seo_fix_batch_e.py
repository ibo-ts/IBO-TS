# -*- coding: utf-8 -*-
"""Batch E: per-path canonical/hreflang + twitter:url (no PnL edits)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SHELLS = [os.path.join(ROOT, 'frontend', 'index.html'),
          os.path.join(ROOT, 'backend', 'static', 'index.html'),
          os.path.join(ROOT, 'pages', 'index.html')]

OLD = """        var selfUrl = isIr ? 'https://ibo-ts.ir/' : 'https://ibo-ts.com/';
        var otherUrl = isIr ? 'https://ibo-ts.com/' : 'https://ibo-ts.ir/';"""
NEW = """        var path = (location.pathname || '/').replace(/\\/+$/, '') || '/';
        var pagePath = path === '/' ? '/' : path + '/';
        var selfUrl = (isIr ? 'https://ibo-ts.ir' : 'https://ibo-ts.com') + pagePath;
        var otherUrl = (isIr ? 'https://ibo-ts.com' : 'https://ibo-ts.ir') + pagePath;"""

OLD_TW = """        var ol = document.querySelector('meta[property="og:locale"]');
        if (ol) ol.content = isIr ? 'fa_IR' : 'en_US';"""
NEW_TW = """        var ol = document.querySelector('meta[property="og:locale"]');
        if (ol) ol.content = isIr ? 'fa_IR' : 'en_US';
        var tu = document.querySelector('meta[property="twitter:url"]');
        if (tu) tu.content = selfUrl;"""

for p in SHELLS:
    t = open(p, encoding='utf-8').read()
    before = len(t)
    if OLD in t:
        t = t.replace(OLD, NEW, 1)
    elif 'var pagePath =' not in t:
        raise RuntimeError('canonical anchor missing: ' + p)
    if OLD_TW in t:
        t = t.replace(OLD_TW, NEW_TW, 1)
    open(p, 'w', encoding='utf-8').write(t)
    print(os.path.relpath(p, ROOT), before, '->', len(t))
