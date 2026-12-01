# -*- coding: utf-8 -*-
"""Add an accessible h1 to the /signals route without rebuilding the bundle."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SHELLS = [os.path.join(ROOT, 'frontend', 'index.html'),
          os.path.join(ROOT, 'backend', 'static', 'index.html'),
          os.path.join(ROOT, 'pages', 'index.html')]
BLOCK = '''    <!-- Accessible h1 for /signals (sr-only; removed by store-safe layer in APKs). -->
    <script>
      (function () {
        var p = (location.pathname || '').replace(/\\/+$/, '');
        if (p !== '/signals') return;
        function add() {
          var main = document.querySelector('main') || document.body;
          if (!main || main.querySelector('h1')) return;
          var h = document.createElement('h1');
          h.textContent = /ibo-ts\\.ir/i.test(location.hostname)
            ? '\\u0645\\u06cc\\u0632 \\u0633\\u06cc\\u06af\\u0646\\u0627\\u0644\\u0647\\u0627\\u06cc \\u0645\\u0639\\u0627\\u0645\\u0644\\u0627\\u062a\\u06cc \\u0632\\u0646\\u062f\\u0647'
            : 'Live Trading Signals Desk';
          h.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap';
          main.prepend(h);
        }
        add();
        new MutationObserver(add).observe(document.body, { childList: true, subtree: true });
      })();
    </script>
'''
for p in SHELLS:
    t = open(p, encoding='utf-8').read()
    if 'Accessible h1 for /signals' in t:
        print('skip', os.path.relpath(p, ROOT)); continue
    t = t.replace('</body>', BLOCK + '</body>', 1)
    open(p, 'w', encoding='utf-8').write(t)
    print('patched', os.path.relpath(p, ROOT), len(t))
