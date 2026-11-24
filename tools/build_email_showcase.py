# -*- coding: utf-8 -*-
import sys
import json
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))


def build_email_showcase():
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
    :root {{
      --bg: #f8fafc;
      --card-bg: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --text-muted: #64748b;
      --primary: #0284c7;
      --primary-hover: #0369a1;
      --active-bg: #e0f2fe;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Vazirmatn', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      display: flex;
      flex-direction: column;
      height: 100vh;
      overflow: hidden;
    }}
    header {{
      background: var(--card-bg);
      border-bottom: 1px solid var(--border);
      padding: 16px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-shrink: 0;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}
    .brand h1 {{
      font-size: 18px;
      font-weight: 800;
      color: var(--text);
    }}
    .badge {{
      background: #ecfdf5;
      color: #059669;
      font-size: 11px;
      font-weight: 700;
      padding: 4px 8px;
      border-radius: 9999px;
      border: 1px solid #a7f3d0;
    }}
    .main-container {{
      display: flex;
      flex: 1;
      overflow: hidden;
    }}
    .sidebar {{
      width: 320px;
      background: var(--card-bg);
      border-left: 1px solid var(--border);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      overflow-y: auto;
      flex-shrink: 0;
    }}
    .tab-btn {{
      width: 100%;
      text-align: right;
      padding: 12px 14px;
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      color: var(--text);
      background: transparent;
      border: 1px solid transparent;
      border-radius: 8px;
      cursor: pointer;
      transition: all 0.15s ease;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }}
    .tab-btn:hover {{
      background: #f1f5f9;
      border-color: var(--border);
    }}
    .tab-btn.active {{
      background: var(--active-bg);
      color: var(--primary);
      border-color: #bae6fd;
      font-weight: 700;
    }}
    .viewer {{
      flex: 1;
      display: flex;
      flex-direction: column;
      background: #f1f5f9;
      position: relative;
    }}
    .viewer-header {{
      background: var(--card-bg);
      border-bottom: 1px solid var(--border);
      padding: 10px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 13px;
      color: var(--text-muted);
    }}
    iframe {{
      width: 100%;
      height: 100%;
      border: none;
      background: #f8fafc;
    }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <img src="logo.png" alt="IBO-TS Logo" style="height: 32px; width: 32px; object-fit: contain;">
      <h1>IBO-TS ویترین زنده قالب‌های ایمیل معاملاتی (React Light UI)</h1>
      <span class="badge">تایید شده ۱۰۰٪</span>
    </div>
  </header>

  <div class="main-container">
    <div class="sidebar">
{btn_list}
    </div>
    <div class="viewer">
      <div class="viewer-header">
        <span id="active-title">1. کد احراز هویت ثبت‌نام (فارسی - ibo-ts.ir)</span>
        <span>پیش‌نمایش HTML زنده</span>
      </div>
      <iframe id="frame" src="about:blank"></iframe>
    </div>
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
    return preview_html


if __name__ == "__main__":
    build_email_showcase()
