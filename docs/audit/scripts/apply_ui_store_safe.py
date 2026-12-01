# -*- coding: utf-8 -*-
"""Batch F2: unified design-system CSS + store-safe DOM scrubber for APK UAs.

No changes to the React bundle and no changes to PnL/strategy files.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SHELLS = [os.path.join(ROOT, 'frontend', 'index.html'),
          os.path.join(ROOT, 'backend', 'static', 'index.html'),
          os.path.join(ROOT, 'pages', 'index.html')]

CSS_LINK = '    <link rel="stylesheet" href="/design-system.css" />\n'

SCRUB = '''    <!-- Store-safe layer: APK WebViews must never expose the word "signal". -->
    <script>
      (function () {
        var ua = (navigator.userAgent || '');
        if (!/IBO-TS-App/i.test(ua)) return;
        var rx = /signal|\\u0633\\u06cc\\u06af\\u0646\\u0627\\u0644/gi;
        function has(v) { rx.lastIndex = 0; return rx.test(v || ''); }
        function cleanAttrs(el) {
          ['aria-label', 'title', 'placeholder', 'alt'].forEach(function (a) {
            var v = el.getAttribute(a);
            if (v && has(v)) el.setAttribute(a, v.replace(rx, ''));
          });
        }
        function cleanHead() {
          if (has(document.title)) document.title = document.title.replace(rx, '');
          var ms = document.querySelectorAll('meta');
          for (var i = 0; i < ms.length; i++) {
            var v = ms[i].getAttribute('content');
            if (v && has(v)) ms[i].setAttribute('content', v.replace(rx, ''));
          }
        }
        function cleanBody(root) {
          var els = root.querySelectorAll('*');
          for (var i = 0; i < els.length; i++) {
            var el = els[i];
            cleanAttrs(el);
            if (/^(SCRIPT|STYLE)$/.test(el.tagName)) continue;
            if (el.children.length === 0 && has(el.textContent)) {
              var cleaned = el.textContent.replace(rx, '').trim();
              if (!cleaned) { el.remove(); } else { el.textContent = cleaned; }
            }
          }
        }
        cleanHead();
        cleanBody(document.body);
        var ob = new MutationObserver(function () { cleanHead(); cleanBody(document.body); });
        ob.observe(document.body, { childList: true, subtree: true, characterData: true });
      })();
    </script>
'''

for p in SHELLS:
    t = open(p, encoding='utf-8').read()
    if 'design-system.css' not in t:
        anchor = '<link rel="stylesheet" crossorigin href="/dist/assets/main-Dtub2hGS.css">'
        if anchor not in t:
            anchor = 'display=swap" />'
        if anchor in t:
            idx = t.find('\n', t.find(anchor)) + 1
            t = t[:idx] + CSS_LINK + t[idx:]
        else:
            raise RuntimeError('css anchor missing: ' + p)
    if 'Store-safe layer' not in t:
        if '</body>' not in t:
            raise RuntimeError('no body: ' + p)
        t = t.replace('</body>', SCRUB + '</body>', 1)
    open(p, 'w', encoding='utf-8').write(t)
    print('patched', os.path.relpath(p, ROOT), len(t))

for base in ('backend/static', 'pages'):
    src = os.path.join(ROOT, 'backend', 'static', 'design-system.css')
    dst = os.path.join(ROOT, base, 'design-system.css')
    if src != dst:
        open(dst, 'w', encoding='utf-8').write(open(src, encoding='utf-8').read())
        print('wrote', os.path.relpath(dst, ROOT))
