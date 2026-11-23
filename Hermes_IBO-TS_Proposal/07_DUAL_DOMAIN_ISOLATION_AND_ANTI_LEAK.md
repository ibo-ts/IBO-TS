# مجلد ۰۷: پروتکل ایزولاسیون دامنه‌ها و دیدبان تفکر عمیق عدم نشت زبانی
## (Volume 07: Deep Dual-Domain Isolation, Unicode AST Scanning & Anti-Leak Invariants)

**مرجع حاکمیتی:** علی خانی (مالک پلتفرم IBO-TS)  
**ایجنت مجری:** [domain-isolation-auditor](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/agent_specs/domain-isolation-auditor/README.md)  
**موتور نرم‌افزاری:** [tools/domain_isolation_scanner.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/domain_isolation_scanner.py)  
**سیستم قالب‌های ایمیل:** [backend/core/email_templates.py](file:///c:/Users/Administrator/Downloads/IBO-TS/backend/core/email_templates.py)  

---

## ۱. فلسفه ایزولاسیون دو دامنه (Dual-Domain Architectural Separation)

پلتفرم IBO-TS بر روی دو دامنه مستقل با دو فرهنگ و هویت کاربری متمایز فعالیت می‌کند:
1. **`ibo-ts.com` (نسخه بین‌المللی - Global Edition):**  
   مخاطبان این پلتفرم تریدرهای بین‌المللی، شرکای مالی خارجی و صرافی‌های جهانی هستند. وجود حتی یک واژه فارسی یا کاراکتر راست‌به‌چپ (RTL)، حرفه‌ای بودن پلتفرم را زیر سوال می‌برد.
2. **`ibo-ts.ir` (نسخه رسمی ایران - Iran Edition):**  
   مخاطبان این دامنه کاربران ایرانی، بازار سرمایه داخلی و اپراتورهای بومی هستند. متون این دامنه باید ۱۰۰٪ فارسی روان، محلی‌سازی‌شده، راست‌به‌چپ با تایپوگرافی اصیل ایرانی باشد.

---

## ۲. اصول صلب و تخطی‌ناپذیر دو دامنه (Strict Invariants Matrix)

| مولفه فنی | دامنه بین‌الملل (`ibo-ts.com`) | دامنه رسمی ایران (`ibo-ts.ir`) |
|:---|:---|:---|
| **زبان و کاراکترها** | **۱۰۰٪ انگلیسی (`en`)** — ممنوعیت مطلق حتی ۱ کاراکتر فارسی `[\u0600-\u06FF]` | **۱۰۰٪ فارسی (`fa`)** — متون بدنه کاملاً فارسی و بدون واژگان خام ترجمه‌نشده |
| **جهت‌بندی صفحه** | `dir="ltr"` | `dir="rtl"` |
| **فونت رسمی** | `Inter`, `Plus Jakarta Sans`, `SF Pro` | `Vazirmatn` (وزیرمتن خوانا و شکیل) |
| **ایمیل فرستنده** | `auth@ibo-ts.com`, `support@ibo-ts.com` | `auth@ibo-ts.ir`, `support@ibo-ts.ir` |
| **کلید ترانسپورت ایمیل** | `RESEND_API_KEY_COM` | `RESEND_API_KEY_IR` |
| **نمایش تاریخ و زمان** | تاریخ میلادی استاندارد UTC | تاریخ شمسی / جلالی دقیق |
| **فونت اعداد و کد OTP** | فونت مونو (`JetBrains Mono`) در چیدمان LTR | فونت مونو (`JetBrains Mono`) بدون آسیب به راست‌به‌چپ |

---

## ۳. کیس استادی واقعی: کشف و اصلاح باگ نشت زبانی در استقرار زنده

در جریان تست اولیه و اسکن عمیق کدهای پروژه توسط اسکنر خودکار [tools/domain_isolation_scanner.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/domain_isolation_scanner.py)، دیدبان تفکر عمیق یک نشت واقعی در قالب‌های ایمیل کشف کرد:

### شرح باگ کشف‌شده:
در فایل [email_templates.py](file:///c:/Users/Administrator/Downloads/IBO-TS/backend/core/email_templates.py) و در فوتر تمامی قالب‌های ۶ گانه ایمیل، عبارت پشتیبانی تلگرام به صورت زیر درج شده بود:
```html
support@ibo-ts.com &bull; تلگرام: @ibots_support_bot
```
کلمه فارسی **`تلگرام:`** (۶ کاراکتر یونیکد عربی/فارسی) در ایمیل‌های ارسالی به دامنه انگلیسی `.com` درج می‌شد که نقض آشکار اصل ایزولاسیون بود!

### اصلاح هوشمندانه:
دیدبان تفکر عمیق بلافاصله کد را به ساختار داینامیک زیر تغییر داد:
```python
telegram_label = "تلگرام:" if is_rtl else "Telegram:"
# در فوتر دامنه .com:
# support@ibo-ts.com • Telegram: @ibots_support_bot
# در فوتر دامنه .ir:
# support@ibo-ts.ir • تلگرام: @ibots_support_bot
```

پس از اصلاح، نتیجه اسکن مجدد به وضعیت قطعی زیر رسید:
```
============================================================
IBO-TS DEEP FA/EN DOMAIN ISOLATION & ANTI-LEAK REPORT
============================================================
Overall Status:          PASSED
Zero-Leak Verified:      True
Email Templates Tested:  12
Static Files Tested:     19
.COM Leaks (FA in EN):   0
.IR Leaks (EN in FA):    0
Static Violations:       0
============================================================
✅ 100% PERFECT ISOLATION: Zero cross-domain leakage detected!
```

---

## ۴. معماری اسکنر یونیکد و AST (How the Scanner Works)

```mermaid
flowchart TD
    Scan["آغاز اسکن عمیق: python tools/domain_isolation_scanner.py"] --> Render["رندر کلیه ۶ قالب ایمیل برای هر دو دامنه (.com و .ir)"]
    Render --> AST["تحلیل درخت نحوی (AST) و عبارات منظم یونیکد"]
    
    AST --> Check1["بررسی دامنه .com:\nre.findall(r'[\u0600-\u06FF]', html_and_subject)"]
    Check1 -- یافتن کاراکتر فارسی --> Fail1["❌ رد فوری و گزارش شماره خط نشت فارسی"]
    Check1 -- صفر کاراکتر فارسی --> Check2["بررسی دامنه .ir:\nبررسی جهت dir='rtl' و عدم وجود متون ترجمه‌نشده"]
    
    Check2 -- نقص چیدمان یا انگلیسی --> Fail2["❌ رد فوری و الزام به تصحیح فارسی"]
    Check2 -- انطباق کامل --> Pass["✅ تایید ۱۰۰٪ ایزولاسیون بدون نشت"]
```

با این پروتکل، هیچ امکانی برای نشت تصادفی زبان یا به‌هم‌ریختگی ظاهری در پلتفرم وجود ندارد.
