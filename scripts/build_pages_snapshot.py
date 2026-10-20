#!/usr/bin/env python3
"""Build GitHub Pages landing — always mirrors the official project template.

Single source of truth: backend/static/  (the actual IBO-TS 2026 template)
Output stage/: same template with relative paths + pages-only graceful toasts.
"""
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "backend", "static")
STAGE = os.path.join(ROOT, "stage")

if os.path.exists(STAGE):
    shutil.rmtree(STAGE)

# Root-level files + keep assets under /static/... exactly like production paths
os.makedirs(os.path.join(STAGE, "static"), exist_ok=True)
for name in ["index.html", "manifest.json", "sw.js", "404.html", "500.html"]:
    p = os.path.join(SRC, name)
    if os.path.exists(p):
        shutil.copy2(p, os.path.join(STAGE, name))
for sub in ["css", "js", "assets"]:
    src_sub = os.path.join(SRC, sub)
    if os.path.isdir(src_sub):
        shutil.copytree(src_sub, os.path.join(STAGE, "static", sub))

index_path = os.path.join(STAGE, "index.html")
html = open(index_path, encoding="utf-8").read()

# 1) Absolute → relative asset paths (Pages hosts under /IBO-TS/)
html = html.replace('href="/static/', 'href="static/')
html = html.replace('src="/static/', 'src="static/')
html = html.replace('href="/manifest.json"', 'href="manifest.json"')
html = html.replace("register('/sw.js')", "register('sw.js')")
html = html.replace('href="/sw.js"', 'href="sw.js"')
html = html.replace('src="/sw.js"', 'src="sw.js"')

# 2) APK download links → GitHub Releases (Asset lives there)
html = html.replace(
    "/download/ibo-ts-trader.apk",
    "https://github.com/irancoincfb-star/IBO-TS/releases",
)

# 3) Pages-only graceful mode: template stays 1:1, but any action that needs the
#    live backend (auth/payment) shows a friendly toast instead of a raw error.
snapshot_script = """
    <script>
      // GitHub Pages snapshot — the live backend serves the real app on ibo-ts.com
      window.addEventListener('DOMContentLoaded', function () {
        function pagesToast() {
          if (typeof showToast === 'function') {
            showToast('سامانه اصلی روی ibo-ts.com در حال راه‌اندازی است — فعلاً از اپلیکیشن اندروید استفاده کنید.', 'info');
          }
        }
        ['handleRegister', 'handleLogin', 'handleOtpVerification', 'handleCryptoPaymentSubmit',
         'triggerStorePurchaseIntent', 'handleStoreTokenSubmit', 'selectPlanToPurchase']
          .forEach(function (fn) {
            if (typeof window[fn] === 'function') {
              window[fn] = function (e) {
                if (e && e.preventDefault) e.preventDefault();
                pagesToast();
              };
            }
          });
      });
    </script>
  </body>
</html>
"""
html = re.sub(r"</body>\s*</html>\s*$", snapshot_script, html)

open(index_path, "w", encoding="utf-8").write(html)
print("stage built:", STAGE)
