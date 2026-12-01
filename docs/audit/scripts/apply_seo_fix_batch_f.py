# -*- coding: utf-8 -*-
"""Batch F: deferred per-domain meta (og/twitter URL + locale).

The original head script runs before <meta> tags are parsed, so its meta
updates silently no-op. This small script is injected at the end of <head>,
after every meta tag exists.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SHELLS = [os.path.join(ROOT, 'frontend', 'index.html'),
          os.path.join(ROOT, 'backend', 'static', 'index.html'),
          os.path.join(ROOT, 'pages', 'index.html')]

BLOCK = '''    <!-- Deferred per-domain metadata: runs after all <meta> tags are parsed. -->
    <script>
      (function () {
        var host = (location.hostname || '').toLowerCase();
        var isIr = host.indexOf('ibo-ts.ir') !== -1;
        var path = (location.pathname || '/').replace(/\\/+$/, '') || '/';
        var selfUrl = (isIr ? 'https://ibo-ts.ir' : 'https://ibo-ts.com') + (path === '/' ? '/' : path + '/');
        var set = function (sel, value) {
          var m = document.querySelector(sel);
          if (m) m.content = value;
        };
        set('meta[property="og:url"]', selfUrl);
        set('meta[property="twitter:url"]', selfUrl);
        set('meta[property="og:locale"]', isIr ? 'fa_IR' : 'en_US');
      })();
    </script>
'''

for p in SHELLS:
    t = open(p, encoding='utf-8').read()
    if 'Deferred per-domain metadata' in t:
        print('skip', os.path.relpath(p, ROOT))
        continue
    if '</head>' not in t:
        raise RuntimeError('no head: ' + p)
    t = t.replace('</head>', BLOCK + '</head>', 1)
    open(p, 'w', encoding='utf-8').write(t)
    print('patched', os.path.relpath(p, ROOT), len(t))
