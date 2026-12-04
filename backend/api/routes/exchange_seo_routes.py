from __future__ import annotations
"""Programmatic SEO/AEO/GEO Landing Pages for all 18 Supported Exchanges.

Serves fast, indexable, dual-domain (EN on ibo-ts.com / FA RTL on ibo-ts.ir)
HTML5 pages at `/exchange/{slug}` with Schema.org JSON-LD (`SoftwareApplication`
+ `FAQPage`) and direct conversion CTAs to `/pricing`.
"""


import html
import json
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

router = APIRouter(tags=["Programmatic SEO Exchanges"])

EXCHANGES_CATALOG: dict[str, dict[str, str]] = {
    "binance": {"en": "Binance", "fa": "بایننس", "type": "global"},
    "bybit": {"en": "Bybit", "fa": "بای‌بیت", "type": "global"},
    "bitunix": {"en": "Bitunix", "fa": "بیت‌یونیکس", "type": "global"},
    "bingx": {"en": "BingX", "fa": "بینگ‌ایکس", "type": "global"},
    "okx": {"en": "OKX", "fa": "اوکی‌ایکس", "type": "global"},
    "gateio": {"en": "Gate.io", "fa": "گیت‌آی‌او", "type": "global"},
    "kucoin": {"en": "KuCoin", "fa": "کوکوین", "type": "global"},
    "mexc": {"en": "MEXC", "fa": "مکسی", "type": "global"},
    "bitget": {"en": "Bitget", "fa": "بیت‌گت", "type": "global"},
    "coinex": {"en": "CoinEx", "fa": "کوین‌اکس", "type": "global"},
    "htx": {"en": "HTX (Huobi)", "fa": "اچ‌تی‌ایکس (هوبی)", "type": "global"},
    "lbank": {"en": "LBank", "fa": "ال‌بانک", "type": "global"},
    "toobit": {"en": "Toobit", "fa": "توبیت", "type": "global"},
    "nobitex": {"en": "Nobitex", "fa": "نوبیتکس", "type": "iran"},
    "wallex": {"en": "Wallex", "fa": "والکس", "type": "iran"},
    "tabdeal": {"en": "Tabdeal", "fa": "تبدیل", "type": "iran"},
    "ramzinex": {"en": "Ramzinex", "fa": "رمزینکس", "type": "iran"},
    "bitpin": {"en": "Bitpin", "fa": "بیت‌پین", "type": "iran"},
}


@router.get("/exchange/{slug}", response_class=HTMLResponse, include_in_schema=False)
async def exchange_seo_landing_page(slug: str, request: Request):
    key = slug.lower().strip()
    ex = EXCHANGES_CATALOG.get(key)
    if not ex:
        raise HTTPException(status_code=404, detail="Exchange not found")

    host = (request.headers.get("host") or "ibo-ts.com").lower()
    is_ir = "ibo-ts.ir" in host
    domain = "ibo-ts.ir" if is_ir else "ibo-ts.com"
    lang = "fa" if is_ir else "en"
    direction = "rtl" if is_ir else "ltr"
    ex_name = ex["fa"] if is_ir else ex["en"]
    canonical = f"https://{domain}/exchange/{key}"

    if is_ir:
        title = f"ربات ترید خودکار {ex_name} | سیگنال هوش مصنوعی IBO-TS"
        desc = (
            f"اتصال امن API صرافی {ex_name} به ربات معامله‌گر خودکار IBO-TS. "
            f"اجرای ۲۴ ساعته معاملات با حد ضرر و تارگت هوشمند، بدون دسترسی برداشت، پرداخت آنی کریپتو."
        )
        h1 = f"ربات ترید هوشمند و اتوتریدر {ex_name}"
        sub = f"حساب {ex_name} خود را با کلید API (بدون دسترسی برداشت) به موتور کوانتومی IBO-TS متصل کنید و ۲۴ ساعته معامله خودکار انجام دهید."
        cta_primary = "شروع و فعال‌سازی اشتراک"
        cta_secondary = "مشاهده کارنامه واقعی"
        faq_q1 = f"آیا اتصال ربات IBO-TS به {ex_name} امن است؟"
        faq_a1 = f"بله، کلیدهای API صرافی {ex_name} با رمزنگاری AES-256 ذخیره می‌شوند و فقط دسترسی معامله (بدون برداشت) نیاز دارند."
    else:
        title = f"{ex_name} Automated Trading Bot & AI Signals | IBO-TS"
        desc = (
            f"Connect {ex_name} via encrypted read+trade API keys to IBO-TS. "
            f"24/7 algorithmic execution, auto TP/SL risk management, and instant no-KYC crypto checkout."
        )
        h1 = f"{ex_name} Automated Trading Bot & AI Signals"
        sub = f"Connect your {ex_name} account using encrypted API keys (zero withdrawal permissions) for 24/7 quantitative execution."
        cta_primary = "View Plans & Activate"
        cta_secondary = "Live Track Record"
        faq_q1 = f"Is connecting {ex_name} to IBO-TS safe?"
        faq_a1 = f"Yes. Your {ex_name} API keys are AES-256 encrypted in our Vault and never require withdrawal permissions."

    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "SoftwareApplication",
                "name": f"IBO-TS {ex['en']} Auto-Trader",
                "applicationCategory": "FinanceApplication",
                "operatingSystem": "Web, Android",
                "url": canonical,
                "description": desc,
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": faq_q1,
                        "acceptedAnswer": {"@type": "Answer", "text": faq_a1},
                    }
                ],
            },
        ],
    }

    page_html = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}" />
  <link rel="canonical" href="{canonical}" />
  <link rel="alternate" hreflang="fa-IR" href="https://ibo-ts.ir/exchange/{key}" />
  <link rel="alternate" hreflang="en" href="https://ibo-ts.com/exchange/{key}" />
  <link rel="alternate" hreflang="x-default" href="https://ibo-ts.com/exchange/{key}" />
  <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 32px 16px; }}
    .card {{ max-width: 780px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 24px; padding: 32px; box-shadow: 0 10px 30px rgba(0,0,0,0.04); }}
    .badge {{ display: inline-block; background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800; }}
    h1 {{ font-size: 28px; margin: 16px 0 12px; line-height: 1.3; }}
    p {{ color: #475569; line-height: 1.7; font-size: 15px; }}
    .actions {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 24px; }}
    .btn-primary {{ background: #2563eb; color: #fff; text-decoration: none; padding: 12px 22px; border-radius: 14px; font-weight: 800; font-size: 14px; }}
    .btn-sec {{ background: #f1f5f9; color: #0f172a; text-decoration: none; padding: 12px 22px; border-radius: 14px; font-weight: 700; font-size: 14px; }}
    .faq {{ margin-top: 28px; padding-top: 20px; border-top: 1px solid #e2e8f0; }}
  </style>
</head>
<body>
  <main class="card">
    <span class="badge">IBO-TS V2.4 • {html.escape(ex['en'])}</span>
    <h1>{html.escape(h1)}</h1>
    <p>{html.escape(sub)}</p>
    <div class="actions">
      <a class="btn-primary" href="/pricing">{html.escape(cta_primary)}</a>
      <a class="btn-sec" href="/performance">{html.escape(cta_secondary)}</a>
    </div>
    <section class="faq">
      <h2>{html.escape(faq_q1)}</h2>
      <p>{html.escape(faq_a1)}</p>
    </section>
  </main>
</body>
</html>"""
    return HTMLResponse(content=page_html, status_code=200)

