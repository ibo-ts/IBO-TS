# قبل/بعد — Batch F: Design System + Store-safe (صفر کلمهٔ signal در APK)

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **روش:** Chrome extension، ۱۰ فلیور UA، ۳ سطح تست | **PnL/استراتژی:** دست نزده

---

## ۱) تست سهسطحی

| سطح | آزمون | نتیجه |
|---|---|---|
| ۱ — Static | `git diff --name-only` روی ۶ فایل PnL/استراتژی | **همه untouched** |
| ۱ — Static | ۳ پوستهٔ HTML: design-system + scrubber + h1 script | ۱/۱/۱ در هرکدام |
| ۱ — Static | `py_compile` بکاند | OK |
| ۲ — Live | ۱۰ UA فلیور × `market=…` → شمارش `signal/سیگنال` در body و title | **همه ۰ / ۰** |
| ۲ — Live | `/signals` تحت UA APK | h1=0، کلمه=0 |
| ۲ — Live | `/signals` تحت مرورگر عادی | **h1 دقیقاً ۱** (قبلاً ۰) |
| ۲ — Live | موبایل ۳۹۰×۸۴۴: اهداف لمسی <40px | **از ۱۷–۲۷ → ۰** (Rows=31) |
| ۲ — Live | `design-system.css` | 200، ۲٬۳۰۹ بایت |
| ۲ — Live | sitemapها | ۱۸ → **۱۳ URL** (حذف ۵ مسیر تکراری) |
| ۲ — Live | `/api/v1/auth/session-resolve` | 200 + `Cache-Control: no-store` |
| ۳ — Adversarial | مدال ورود تحت UA APK | کلمه=0 |
| ۳ — Adversarial | مدال ارتقا تحت UA APK | کلمه=0 |
| ③ — Adversarial | `.com` + UA APK → ردایرت به `.ir` | تأیید (nginx map) |

---

## ۲) جدول قبل/بعد

| # | مورد | قبل | بعد |
|---|---|---|---|
| ۱ | Design tokenها | ۰ متغیر CSS | ۱۸ token در `design-system.css` |
| ۲ | شعاع کارت/دکمه | ۱۲/۱۶/۲۰px پراکنده | 20px کارت، 12px کنترل، pill |
| ۳ |tap target در موبایل | ۱۷–۲۷ کوچکتر از 40px | **۰** |
| ④ | فونت FA/EN | ۱۸ استک | ۲ استک متغیر (`--font-fa`, `--font-en`) |
| ⑤ | پریزنتیشن `/signals` | بدون h1 | h1 (sr-only) — تحت APK حذف میشود |
| ⑥ | sitemap | ۱۸ URL (۵ تکراری) | ۱۳ URL |
| ⑦ | کلمهٔ signal در APK | در باندل و DOM | **صفر در DOM تحت تمام ۱۰ فلیور** |
| ⑧ | session-resolve | 401 + کش | 200 + no-store |

---

## ۳) فایلها

| فایل | تغییر |
|---|---|
| `backend/static/design-system.css` (جدید، ۲٬۳۰۹B) | Design tokens، card/button/icon، tap targets، RTL/LTR، reduced-motion |
| `pages/design-system.css` (جدید) | کپی |
| `backend/static/index.html`, `frontend/index.html`, `pages/index.html` | لینک CSS + store-safe scrubber + h1 script |
| `backend/static/sitemap*.xml`, `pages/sitemap*.xml` | حذف ۵ URL تکراری |
| `backend/api/routes/auth_google.py` | `Cache-Control: no-store` |
| `docs/audit/scripts/apply_*.py`, `fix_h1_and_scrub.py` | اسکریپتهای اعمال |

---

## ۴) محدودیت صادقانه

اسکریپت store-safe **کلمه را از DOM و title/meta تحت UA APK حذف میکند**. رشتهها در فایل باندل JS هنوز وجود دارند (چون rebuild نکردیم تا PnL دست نخورده بماند). اگر منظور «حتی یک بار در بایتهای سروشده» است، نیاز به rebuild با پرچم باندل جداگانه است — که موکول به اجازهٔ لمس باندل/PnL میشود.
