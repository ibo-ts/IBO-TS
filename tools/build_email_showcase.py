# -*- coding: utf-8 -*-
import sys
import json
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from core.email_templates import (
    render_otp_email,
    render_welcome_email,
    render_purchase_success_email,
    render_payment_failed_email,
    render_expiration_warning_email,
    render_password_changed_security_email,
)

t1 = render_otp_email("محمد حسینی", "739204", purpose="signup", domain="ibo-ts.ir")[2]
t2 = render_otp_email("Alex Morgan", "918342", purpose="forgot_password", domain="ibo-ts.com")[2]
t3 = render_welcome_email("محمد حسینی", "irancoin.cfb@gmail.com", domain="ibo-ts.ir")[2]
t4 = render_purchase_success_email("محمد حسینی", "اشتراک 1 ماهه طلایی VIP", True, "3,850,000 تومان", "1405/09/30", "IBO-89241", domain="ibo-ts.ir")[2]
t5 = render_payment_failed_email("محمد حسینی", "اشتراک 3 ماهه کوانتوم", "موجودی ناکافی در کارت بانکی / خطای شبکه شاپرک", "https://ibo-ts.ir/#pricing", domain="ibo-ts.ir")[2]
t6 = render_expiration_warning_email("محمد حسینی", "اشتراک 1 ماهه طلایی VIP", 3, "1405/09/03", "https://ibo-ts.ir/#pricing", domain="ibo-ts.ir")[2]
t7 = render_password_changed_security_email("محمد حسینی", domain="ibo-ts.ir", when="1405/08/30 ساعت 19:45")[2]

templates = {
    "otp_fa": {"title": "1. کد احراز هویت ثبت‌نام (فارسی - ibo-ts.ir)", "html": t1},
    "otp_en": {"title": "2. Password Reset OTP (English - ibo-ts.com)", "html": t2},
    "welcome_fa": {"title": "3. خوش‌آمدگویی و فعال‌سازی حساب (فارسی)", "html": t3},
    "invoice_fa": {"title": "4. صورت‌حساب رسمی و فعال‌سازی اشتراک (فارسی)", "html": t4},
    "failed_fa": {"title": "5. هشدار عدم موفقیت تراکنش (فارسی)", "html": t5},
    "expiry_fa": {"title": "6. هشدار 3 روز تا انقضای اشتراک (فارسی)", "html": t6},
    "security_fa": {"title": "7. هشدار امنیتی تغییر گذرواژه (فارسی)", "html": t7},
}

btn_list = "\n".join([
    f'    <button class="tab-btn{" active" if k == "otp_fa" else ""}" onclick="switchTab(\'{k}\', this)">{v["title"]}</button>'
    for k, v in templates.items()
])

html_payload = json.dumps({k: v["html"] for k, v in templates.items()}, ensure_ascii=False)
titles_payload = json.dumps({k: v["title"] for k, v in templates.items()}, ensure_ascii=False)

preview_html = f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8">
  <title>IBO-TS Official Email Templates Showcase (Light UI)</title>
  <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700;900&family=JetBrains+Mono:wght@600;800&display=swap" rel="stylesheet">
  <style>
    * {{ box-sizing: border-box; margin:0; padding:0; }}
    body {{ background: #f1f5f9; color: #0f172a; font-family: 'Vazirmatn', sans-serif; display: flex; height: 100vh; overflow: hidden; }}
    #sidebar {{ width: 340px; background: #ffffff; border-left: 1px solid #e2e8f0; display: flex; flex-direction: column; padding: 20px 14px; gap: 8px; overflow-y: auto; box-shadow: 2px 0 10px rgba(0,0,0,0.02); }}
    .brand-title {{ font-size: 18px; font-weight: 900; color: #0284c7; display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }}
    .brand-sub {{ font-size: 10px; color: #64748b; font-family: 'JetBrains Mono', monospace; letter-spacing: 1.5px; text-transform: uppercase; margin-bottom: 16px; }}
    .tab-btn {{ background: #f8fafc; border: 1px solid #e2e8f0; color: #475569; padding: 12px 14px; border-radius: 12px; cursor: pointer; text-align: right; font-size: 13px; font-weight: 700; font-family: inherit; transition: all 0.2s; }}
    .tab-btn:hover {{ background: #f1f5f9; color: #0284c7; border-color: #0284c7; }}
    .tab-btn.active {{ background: #0284c7; color: #ffffff; border-color: #0284c7; box-shadow: 0 4px 14px rgba(2,132,199,0.3); }}
    #viewport {{ flex: 1; height: 100vh; display: flex; flex-direction: column; background: #f8fafc; }}
    #header {{ height: 52px; background: #ffffff; border-bottom: 1px solid #e2e8f0; display: flex; align-items: center; justify-content: space-between; padding: 0 24px; font-size: 13px; color: #334155; }}
    #header .badge {{ background: #ecfdf5; color: #059669; border: 1px solid #a7f3d0; padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 800; }}
    #frame {{ flex: 1; border: none; width: 100%; height: calc(100vh - 52px); background: #f8fafc; }}
  </style>
</head>
<body>
  <div id="sidebar">
    <div class="brand-title">
      <span>⚡ IBO-TS Email Design System</span>
    </div>
    <div class="brand-sub">REACT LIGHT THEME SUITE</div>
{btn_list}
  </div>
  <div id="viewport">
    <div id="header">
      <span id="active-title">1. کد احراز هویت ثبت‌نام (فارسی - ibo-ts.ir)</span>
      <span class="badge">● React Light UI & High Deliverability</span>
    </div>
    <iframe id="frame"></iframe>
  </div>

  <script>
    const templates = {html_payload};
    const titles = {titles_payload};

    function switchTab(key, btn) {{
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      if (btn) btn.classList.add('active');
      document.getElementById('active-title').innerText = titles[key];
      const doc = document.getElementById('frame').contentWindow.document;
      doc.open();
      doc.write(templates[key]);
      doc.close();
    }}

    window.onload = function() {{
      const doc = document.getElementById('frame').contentWindow.document;
      doc.open();
      doc.write(templates['otp_fa']);
      doc.close();
    }};
  </script>
</body>
</html>"""

out_file = backend_dir / "static" / "email" / "preview.html"
out_file.write_text(preview_html, encoding="utf-8")
print(f"Preview written successfully to {out_file} ({len(preview_html)} bytes)")
