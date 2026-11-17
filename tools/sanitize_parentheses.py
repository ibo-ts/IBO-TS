import os
import re

dirs = ["backend/static", "pages", "pages/static"]

# Mapping of replacements for Persian files:
replacements = [
    # about.html
    (r'معامله\s*\(\s*Trade\s*\)', 'معامله'),
    (r'برداشت\s*\(\s*Withdrawal\s*\)', 'برداشت وجه'),
    (r'\(\s*Trade\s*\)', ''),
    (r'\(\s*Withdrawal\s*\)', ''),
    
    # ai.html
    (r'مدل‌های زبانی\s*\(\s*LLM\s*/\s*AEO\s*\)', 'مدل‌های پردازش داده و موتورهای پاسخ‌دهی'),
    (r'زبان:\s*فارسی\s*\(\s*fa-IR\s*\)', 'زبان: فارسی'),
    (r'پرداخت اشتراک با USDT\s*\(\s*TRC20/BEP20/TON\s*\)', 'پرداخت اشتراک با تتر در شبکه‌های رسمی'),
    
    # download.html
    (r'وب‌اپلیکیشن\s*\(\s*PWA\s*\)', 'نسخه تحت وب پیش‌رونده'),
    
    # index.html
    (r'ویجت رسمی\s*\(\s*iframe\s*\)', 'ویجت رسمی تعبیه‌شده'),
    
    # performance.html
    (r'Winning Trades\s*\(\s*TP\s*\)', 'معاملات موفق حد سود'),
    (r'حد ضرر\s*\(\s*SL\s*\)', 'حد ضرر قطعی'),
    (r'الماس\s*\(\s*S\s*\)', 'سطح الماس'),
    (r'عالی\s*\(\s*A\s*\)', 'سطح ممتاز'),
    (r'متوازن\s*\(\s*B\s*\)', 'سطح پایدار'),
    (r'مشکوک\s*\(\s*C\s*\)', 'سطح نیازمند احتیاط'),
    (r'حداکثر افت\s*\(\s*DD\s*\)', 'مهار نوسان نزولی'),
    
    # pricing.html
    (r'پرداخت USDT\s*\(\s*TRC20/BEP20/TON\s*\)', 'پرداخت تتر بر بستر شبکه‌های انتقال معتبر'),
    (r'تتر\s*\(\s*USDT\s*\)', 'تتر'),
    
    # privacy.html
    (r'گاوصندوق امن\s*\(\s*Vault\s*\)', 'گاوصندوق امن رمزشده'),
    
    # settings.html
    (r'کلیدهای صرافی\s*\(\s*Vault\s*\)', 'گاوصندوق امن کلیدها'),
    (r'فیوچرز\s*\(\s*Futures\s*\)', 'معاملات تعهدی و مشتقه'),
    (r'اسپات\s*\(\s*Spot\s*\)', 'معاملات اسپات و نقدی'),
    (r'نوبیتکس\s*\(\s*Nobitex\s*\)', 'صرافی نوبیتکس'),
    (r'والکس\s*\(\s*Wallex\s*\)', 'صرافی والکس'),
    (r'رمزینکس\s*\(\s*Ramzinex\s*\)', 'صرافی رمزینکس'),
    (r'بیت‌پین\s*\(\s*Bitpin\s*\)', 'صرافی بیت‌پین'),
    (r'آبان‌تتر\s*\(\s*AbanTether\s*\)', 'صرافی آبان‌تتر'),
    (r'بیت‌24\s*\(\s*Bit24\s*\)', 'صرافی بیت ۲۴'),
    (r'آرزپلاس\s*\(\s*ArzPlus\s*\)', 'صرافی ارزپلاس'),
    (r'بیت‌بارگ\s*\(\s*Bitbarg\s*\)', 'صرافی بیت‌برگ'),
    (r'راستین\s*\(\s*Rastin\s*\)', 'صرافی راستین'),
    (r'محیط معاملاتی\s*\(\s*Demo\s*/\s*Real\s*\)', 'محیط معاملاتی واقعی یا شبیه‌ساز'),
    (r'معاملات واقعی\s*\(\s*Real\s*\)', 'معاملات واقعی در بازار'),
    (r'معاملات آزمایشی\s*\(\s*Demo\s*/\s*Testnet\s*\)', 'معاملات آزمایشی شبیه‌سازی'),
    (r'معاملات آزمایشی\s*\(\s*Demo\s*\)', 'معاملات آزمایشی'),
    (r'حالت واقعی\s*\(\s*Real\s*\)', 'حالت واقعی'),
    (r'کاملاً خصوصی\s*\(\s*Private\s*\)', 'کاملاً اختصاصی و محافظت‌شده'),
    (r'فقط فیوچرز\s*\(\s*Futures\s*\)', 'فقط معاملات تعهدی مشتقه'),
    (r'فقط اسپات\s*\(\s*Spot\s*\)', 'فقط معاملات نقدی بازار'),
    
    # terms.html
    (r'\(USDT روی TRC20/BEP20/TON\)', 'تتر بر روی شبکه‌های تایید شده'),
    (r'\(TRC20/BEP20/TON\)', 'شبکه‌های انتقال تایید شده'),
]

files_modified = 0

for d in dirs:
    if not os.path.exists(d):
        continue
    for fname in sorted(os.listdir(d)):
        if not fname.endswith('.html'):
            continue
        fpath = os.path.join(d, fname)
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        orig_content = content
        for pattern, repl in replacements:
            content = re.sub(pattern, repl, content)
        
        if content != orig_content:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Cleaned {fpath}")
            files_modified += 1

print(f"Total files updated: {files_modified}")

