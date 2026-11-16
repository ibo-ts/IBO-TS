import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

files_to_check = [
    repo_root / "backend" / "static" / "js" / "template.js",
    repo_root / "backend" / "static" / "js" / "purchase.js",
    repo_root / "backend" / "static" / "js" / "app.js",
]

for fp in files_to_check:
    c = fp.read_text(encoding="utf-8")
    orig = c

    if fp.name == "template.js":
        # Fix lines 244-245
        c = c.replace("chip.title = 'پروفایل کاربری — ' + name;", "chip.title = t('پروفایل کاربری — ', 'User Profile — ') + name;")
        c = c.replace("chip.setAttribute('aria-label', 'پروفایل کاربری — ' + name);", "chip.setAttribute('aria-label', t('پروفایل کاربری — ', 'User Profile — ') + name);")

    elif fp.name == "purchase.js":
        # Add isEn check and wrap all UI text
        header = """// Multi-Domain Language & UI Locale Detection
(function(){
  const isEn = (document.documentElement.lang || '').toLowerCase().startsWith('en') ||
               /ibo-ts\\.com/i.test(window.location.hostname || '') ||
               window.location.pathname.startsWith('/en');
  function t(fa, en) { return isEn ? en : fa; }
  window.__t_purchase = t;
})();
"""
        if "window.__t_purchase" not in c:
            c = header + c
            # Replace common Persian strings with __t_purchase
            replacements = {
                "'شبکه ترون (TRC-20)'": "window.__t_purchase('شبکه ترون (TRC-20)', 'TRON Network (TRC-20)')",
                "'USDT روی شبکه TRON — کمترین کارمزد'": "window.__t_purchase('USDT روی شبکه TRON — کمترین کارمزد', 'USDT on TRON Network — Lowest Fees')",
                "'شبکه BNB (BEP-20)'": "window.__t_purchase('شبکه BNB (BEP-20)', 'BNB Smart Chain (BEP-20)')",
                "'USDT روی زنجیره هوشمند BNB'": "window.__t_purchase('USDT روی زنجیره هوشمند BNB', 'USDT on BNB Smart Chain')",
                "'شبکه TON'": "window.__t_purchase('شبکه TON', 'TON Network')",
                "'USDT روی شبکه تلگرام (The Open Network)'": "window.__t_purchase('USDT روی شبکه تلگرام (The Open Network)', 'USDT on Telegram (The Open Network)')",
                "'آدرس کپی شد!'": "window.__t_purchase('آدرس کپی شد!', 'Address copied!')",
                "'مبلغ کپی شد!'": "window.__t_purchase('مبلغ کپی شد!', 'Amount copied!')",
                "'خطا در اعتبارسنجی'": "window.__t_purchase('خطا در اعتبارسنجی', 'Validation Error')",
                "'در حال راستی‌آزمایی روی بلاکچین...'": "window.__t_purchase('در حال راستی‌آزمایی روی بلاکچین...', 'Verifying on blockchain...')",
                "'پرداخت با موفقیت تایید شد!'": "window.__t_purchase('پرداخت با موفقیت تایید شد!', 'Payment confirmed successfully!')",
            }
            for fa_str, t_call in replacements.items():
                c = c.replace(fa_str, t_call)

    if c != orig:
        fp.write_text(c, encoding="utf-8")
        print(f"Updated {fp.name}")

# Mirror to pages/js
for name in ["template.js", "purchase.js"]:
    src = repo_root / "backend" / "static" / "js" / name
    for target in [repo_root / "pages" / "js" / name, repo_root / "pages" / name, repo_root / "pages" / "static" / "js" / name]:
        if target.parent.exists():
            import shutil
            shutil.copy2(src, target)
            print(f"Mirrored {name} to {target.relative_to(repo_root)}")
