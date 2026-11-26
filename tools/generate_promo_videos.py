"""Generate two identical-structure HD promotional MP4 videos (EN & FA)
by recording the live IBO-TS platforms (https://ibo-ts.com and https://ibo-ts.ir)
with Playwright and converting to H.264 MP4 via Playwright's bundled ffmpeg.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "exports" / "promo"
RAW_DIR = OUT_DIR / "_raw"

FFMPEG_CANDIDATES = list(
    (Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright").glob("ffmpeg-*/ffmpeg-win64.exe")
)


def _find_ffmpeg() -> str:
    if FFMPEG_CANDIDATES:
        return str(FFMPEG_CANDIDATES[0])
    return "ffmpeg"


SCENES = {
    "en": {
        "url": "https://ibo-ts.com",
        "dir": "ltr",
        "font": "'Inter', system-ui, sans-serif",
        "cta_brand": "IBO-TS.COM",
        "captions": {
            "hero": ("ALGORITHMIC & AI QUANTITATIVE TRADING", "18 Global Exchanges • 24/7 Automated Execution"),
            "kpi": ("PROVEN LIVE PERFORMANCE", "+45,403.4% Cumulative Growth • 99.4% Capital Protection"),
            "performance": ("TRANSPARENT PROFIT TRACK RECORD", "Real Equity Curve & Verified Trade History"),
            "signals": ("LIVE AI MARKET RADAR", "High-Confidence Entries with Auto TP & Stop-Loss"),
            "pricing": ("START AUTOMATED TRADING TODAY", "Instant Crypto Checkout • 15% Instant USDT Affiliate"),
        },
    },
    "fa": {
        "url": "https://ibo-ts.ir",
        "dir": "rtl",
        "font": "'Vazirmatn', 'Tahoma', sans-serif",
        "cta_brand": "IBO-TS.IR",
        "captions": {
            "hero": ("سامانه هوشمند معاملات الگوریتمی و کوانتومی", "اتصال به ۱۸ صرافی بین‌المللی و ایرانی • اجرای خودکار ۲۴ ساعته"),
            "kpi": ("کارنامه واقعی و شفاف سودآوری", "رشد تجمعی +45,403.4% • ۹۹.۴٪ نرخ حفاظت از سرمایه"),
            "performance": ("گزارش زنده عملکرد و معاملات", "نمودار واقعی رشد سرمایه و تاریخچه کامل معاملات موفق"),
            "signals": ("دیده‌بان هوشمند و ربات اتوتریدر", "سیگنال‌های دقیق هوش مصنوعی با تارگت و حد ضرر خودکار"),
            "pricing": ("همین امروز ترید خودکار را شروع کنید", "پرداخت آنی رمزارز بدون KYC • ۱۵٪ پورسانت آنی تتر"),
        },
    },
}


def _inject_promo_overlay(page, cfg: dict, title: str, subtitle: str) -> None:
    page.evaluate(
        """([title, subtitle, brand, dir, font]) => {
            let bar = document.getElementById('ibots-promo-overlay');
            if (!bar) {
                bar = document.createElement('div');
                bar.id = 'ibots-promo-overlay';
                bar.style.cssText = `
                    position: fixed;
                    bottom: 22px;
                    left: 50%;
                    transform: translateX(-50%);
                    z-index: 999999;
                    width: 88%;
                    max-width: 980px;
                    background: linear-gradient(135deg, rgba(15,23,42,0.94), rgba(30,58,138,0.94));
                    backdrop-filter: blur(14px);
                    border: 1px solid rgba(96,165,250,0.45);
                    border-radius: 20px;
                    padding: 14px 24px;
                    color: #ffffff;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    gap: 16px;
                    box-shadow: 0 20px 50px rgba(0,0,0,0.35);
                    transition: opacity 0.35s ease;
                    font-family: ${font};
                    direction: ${dir};
                `;
                document.body.appendChild(bar);
            }
            bar.innerHTML = `
                <div style="display:flex;flex-direction:column;gap:4px;">
                    <div style="font-size:17px;font-weight:900;letter-spacing:-0.2px;color:#fff;">${title}</div>
                    <div style="font-size:12.5px;font-weight:600;color:#bfdbfe;">${subtitle}</div>
                </div>
                <div style="flex-shrink:0;background:linear-gradient(90deg,#10b981,#059669);color:#fff;font-weight:900;font-size:13px;padding:8px 16px;border-radius:12px;letter-spacing:0.5px;box-shadow:0 4px 14px rgba(16,185,129,0.4);">
                    ${brand}
                </div>
            `;
        }""",
        [title, subtitle, cfg["cta_brand"], cfg["dir"], cfg["font"]],
    )


def _smooth_scroll(page, target_y: int, steps: int = 20, delay_ms: int = 80) -> None:
    page.evaluate(
        """async ([targetY, steps, delayMs]) => {
            const startY = window.scrollY;
            const delta = targetY - startY;
            for (let i = 1; i <= steps; i++) {
                window.scrollTo(0, startY + (delta * i) / steps);
                await new Promise(r => setTimeout(r, delayMs));
            }
        }""",
        [target_y, steps, delay_ms],
    )


def record_promo(lang: str) -> Path:
    cfg = SCENES[lang]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    final_mp4 = OUT_DIR / f"ibo-ts_promo_{lang}.mp4"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, channel="chrome")
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=1,
            record_video_dir=str(RAW_DIR),
            record_video_size={"width": 1280, "height": 720},
            locale="fa-IR" if lang == "fa" else "en-US",
        )
        page = context.new_page()

        # Scene 1: Dashboard Hero
        page.goto(cfg["url"], wait_until="domcontentloaded", timeout=45000)
        page.wait_for_selector("h1", timeout=20000)
        page.wait_for_timeout(1800)
        _inject_promo_overlay(page, cfg, *cfg["captions"]["hero"])
        page.wait_for_timeout(3200)

        # Scene 2: Scroll to KPIs & Equity Curve
        _inject_promo_overlay(page, cfg, *cfg["captions"]["kpi"])
        _smooth_scroll(page, 540, steps=22, delay_ms=70)
        page.wait_for_timeout(3000)

        # Scene 3: Performance View (/performance)
        page.goto(f"{cfg['url']}/performance", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(2000)
        _inject_promo_overlay(page, cfg, *cfg["captions"]["performance"])
        page.wait_for_timeout(2000)
        _smooth_scroll(page, 480, steps=20, delay_ms=75)
        page.wait_for_timeout(2800)

        # Scene 4: Signals / Market Radar (/signals)
        page.goto(f"{cfg['url']}/signals", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(2000)
        _inject_promo_overlay(page, cfg, *cfg["captions"]["signals"])
        page.wait_for_timeout(2000)
        _smooth_scroll(page, 380, steps=18, delay_ms=70)
        page.wait_for_timeout(2500)

        # Scene 5: Pricing & Instant Crypto Checkout (/pricing)
        page.goto(f"{cfg['url']}/pricing", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(2000)
        _inject_promo_overlay(page, cfg, *cfg["captions"]["pricing"])
        page.wait_for_timeout(2000)
        _smooth_scroll(page, 360, steps=18, delay_ms=70)
        page.wait_for_timeout(3000)

        video_path = Path(page.video.path())
        context.close()
        browser.close()

    ffmpeg_bin = _find_ffmpeg()
    subprocess.run(
        [
            ffmpeg_bin,
            "-y",
            "-i",
            str(video_path),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return final_mp4


if __name__ == "__main__":
    for lang in ("en", "fa"):
        out = record_promo(lang)
        size_mb = out.stat().st_size / (1024 * 1024)
        print(f"GENERATED: {out} ({size_mb:.2f} MB)")