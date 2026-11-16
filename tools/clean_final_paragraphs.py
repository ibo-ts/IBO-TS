import glob
import re
import sys
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo_root))

from tools.translator.memory import TranslationMemory

FINAL_13_PARAGRAPHS = {
    # 1. Paragraph 1
    "IBO-TS یک موتور محاسباتی پیشرفته است که حرکات نقدینگی بازار را لحظه‌به‌لحظه اسکن می‌کند. پس از شناسایی\n موقعیت با احتمال برد بالا، سیگنال صادر شده و در صورت تمایل کاربر به Active‌سازی اتوتریدر، از طریق اتصال\n امن API Key، سفارش در صرافی انتخابی شما اجرا می‌گردد.":
    "IBO-TS is an advanced quantitative computational engine that continuously scans real-time market liquidity orderflow. Upon identifying high-probability setups, signals are generated, and if automated execution is enabled, orders are securely routed to your designated exchange via encrypted API keys.",

    # 2. Paragraph 2
    "اتصال مستقیم سرورهای معاملاتی به درگاه‌های پرسرعت partner exchanges جهت جلوگیری از پدیده اسلیپیج و انحراف قیمت ورود.":
    "Direct institutional gateway connection with partner exchange matching engines to mitigate slippage and order execution drift.",

    # 3. Paragraph 3
    "اجرای بی‌نقص استراتژی‌ها بدون خستگی، تردید یا طمع. ربات IBO-TS Signals معتبر را دریافت کرده و مستقیماً روی حساب صرافی شما معامله می‌کند.":
    "Flawless strategy execution without fatigue, hesitation, or emotional bias. The IBO-TS bot processes verified signals and trades directly on your connected exchange account.",

    # 4. Paragraph 4
    "امکان تنظیم سقف اهرم، سقف معاملات همزمان، انتخاب ارزهای مجاز و فیلتر کردن designated exchanges متناسب با استراتژی فردی شما.":
    "Configurable leverage limits, maximum concurrent positions, currency whitelisting, and custom exchange filtering aligned with your risk management strategy.",

    # 5. Paragraph 5
    "امکان خروج آنی و بسته شدن تمام پوزیشن‌های باز و لغو کلیه سفارش‌ها در connected exchanges تنها با فشردن یک کلید در نوسانات شدید بازار.":
    "Instant emergency kill-switch to market-close all active positions and cancel pending orders across connected exchanges with a single click during extreme volatility.",

    # 6. Paragraph 6
    "تنظیم خودکار سفارش‌های خروج تارگت و Stop Loss بلافاصله پس از پر شدن سفارش ورود در سرور صرافی بدون نیاز به حضور آنلاین کاربر.":
    "Automated take-profit targets and stop-loss bracket order submission directly to exchange servers immediately upon entry fill, eliminating manual monitoring.",

    # 7. Paragraph 7
    "خیر! دارایی‌های شما به طور کامل در حساب صرافی شخصی خودتان باقی می‌ماند. شما صرفاً مجوزهای معامله را در\n کلید API Active می‌کنید و تیک مجوز برداشت وجه خاموش است. دسترسی به وجوه شما برای هیچ شخص ثالثی مقدور نیست.":
    "No! Your digital assets remain entirely in your personal exchange custody. You only grant trade-execution permissions via API keys, with withdrawal access strictly disabled. No third party ever has custody of your funds.",

    # 8. Paragraph 8
    "خیر، موتور تریدینگ IBO-TS روی کلاسترهای ابری 24/7 اختصاصی با آپ‌تایم 99.9% Active است و مستقل از روشن یا\n خاموش بودن دیوایس یا اینترنت کاربر، کلیه Take Profitها و Stop Lossها را مستقیماً در صرافی مدیریت می‌کند.":
    "No, the IBO-TS trading engine operates 24/7 on dedicated cloud clusters with 99.9% uptime, managing all TP and SL orders directly on the exchange regardless of device or network connectivity.",

    # 9. Paragraph 9
    "در international exchanges نظیر بایننس، بای‌بیت، بیت‌یونیکس و اوکی‌اکس، معاملات بر مبنای قراردادهای فیوچرز\n USDT با اهرم کنترل‌شده و Stop Loss سخت‌گیرانه اجرا می‌شوند. در domestic exchanges نظیر نوبیتکس، والکس، تبدیل\n و آبان‌تتر، معاملات روی بازار اسپات اجرا شده و موجودی به صورت تتر معادل مدیریت می‌شود.":
    "On international exchanges like Binance, Bybit, BitUnix, and OKX, trades execute via USDT Futures contracts with controlled leverage and strict stop-loss orders. On domestic exchanges like Nobitex, Wallex, Tabdil, and AbanTether, trades execute in the Spot market with USDT parity management.",

    # 10. Paragraph 10
    "در international exchanges، هر معامله بر مبنای 1% از موجودی تتر وارد می‌شود تا ریسک بازار خرد شود. در\n domestic exchanges نیز کل دارایی به تتر سنجیده شده و در مارکت اسپات ترید می‌گردد.":
    "On international exchanges, each trade enters based on 1% of total USDT balance to diversify and mitigate market risk. On domestic platforms, total assets are evaluated in USDT terms and traded on spot orderbooks.",

    # 11. Paragraph 11
    "هر سیگنال با نقطه ورود دقیق، Stop Loss معین، اهرم مجاز و سه سطح خروج سود مرحله‌ای صادر می‌شود و بی‌درنگ در تاریخچه عمومی ذخیره می‌گردد.":
    "Every signal is issued with precise entry price, defined Stop Loss, allowed leverage, and 3-tier take-profit targets, recorded immediately to public history.",

    # 12. Paragraph 12
    "پرداخت از طریق رمزارز تتر USDT روی شبکه‌های TRC20 و BEP20 و TON با راستی‌آزمایی آنی بلاکچین و Active‌سازی\n فوری ثانیه‌شمار اشتراک انجام می‌شود.":
    "Payments via Tether USDT on TRC20, BEP20, and TON networks with instant on-chain blockchain verification and real-time subscription timer activation.",

    # 13. Paragraph 13
    "گزارش آماری دقیق Profit & Loss استخراج‌شده از تاریخچه معاملات بسته شده. Absolute transparency in win-rate assessment,\n without exposing proprietary quantitative algorithm weights.":
    "Verified statistical Profit & Loss reporting extracted from closed order history. Absolute transparency in win-rate assessment, without exposing proprietary quantitative algorithm weights."
}

def clean_final_13():
    en_dirs = [
        repo_root / "backend" / "static" / "en",
        repo_root / "pages" / "en"
    ]
    
    # Store in TM
    tm = TranslationMemory()
    for fa, en in FINAL_13_PARAGRAPHS.items():
        tm.store(fa.strip(), en.strip(), "fa", "en", category="pure_curated_paragraph")

    cleaned_files = 0
    for base_dir in en_dirs:
        for p in base_dir.rglob("*.html"):
            content = p.read_text(encoding="utf-8", errors="ignore")
            original = content
            
            for fa, en in FINAL_13_PARAGRAPHS.items():
                # Direct match
                content = content.replace(fa, en)
                # Normalized spaces and zwnj variations
                fa_var1 = fa.replace("\u200c", "")
                fa_var2 = fa.replace("\u200c", " ")
                fa_var3 = fa.replace("\n ", " ")
                fa_var4 = fa.replace("\n", " ")
                content = content.replace(fa_var1, en).replace(fa_var2, en).replace(fa_var3, en).replace(fa_var4, en)

            if content != original:
                p.write_text(content, encoding="utf-8")
                cleaned_files += 1

    print(f"Replaced remaining 13 complex paragraphs in {cleaned_files} files.")

if __name__ == "__main__":
    clean_final_13()

