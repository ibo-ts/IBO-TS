# IBO-TS Branding Assets & High-Converting Marketing Slogans

**Document ID:** IBO-TS-BRAND-AND-SLOGANS  
**Version:** 1.0.0  
**Authority:** Ali Khani (Project Owner) & Core Architecture Squad  

---

## Part 1: Canonical Branding Assets (Single Source of Truth)

All client platforms, web apps, mobile apps, service workers, and transactional emails must derive visual branding from the single source of truth managed via `tools/branding_assets_manager.py`.

### 1. Master Master Assets
| Role | Path | Dimensions / Type | Description |
|------|------|-------------------|-------------|
| **High-Res Master** | `backend/static/assets/icons/icon-512.png` | 512x512 PNG | High-density base for app icons & splash |
| **Transparent Master** | `backend/static/assets/ibots_logo_transparent.png` | 256x256 PNG | Alpha-channel logo for web UI & headers |
| **Vector Master** | `backend/static/email/logo.svg` | SVG Vector | Lossless vector logo for transactional emails |

### 2. Registered Target Derivatives
| Target Key | Path | Size | Purpose |
|------------|------|------|---------|
| `web_favicon` | `backend/static/favicon.ico` | 16/32/48 ICO | Browser tab favicon |
| `pwa_icon_192` | `backend/static/assets/icons/icon-192.png` | 192x192 PNG | PWA medium icon & Service Worker push |
| `pwa_icon_512` | `backend/static/assets/icons/icon-512.png` | 512x512 PNG | PWA splash icon & high-res launcher |
| `web_transparent_logo`| `backend/static/assets/ibots_logo_transparent.png` | 256x256 PNG | Header & navigation transparent brand |
| `email_logo_png` | `backend/static/email/logo.png` | 96x96 PNG | Transactional email raster fallback |
| `email_logo_svg` | `backend/static/email/logo.svg` | Vector SVG | Transactional email primary logo |
| `android_asset_logo` | `android/app/src/main/assets/ibo_logo.png` | 256x256 PNG | Offline fallback for Android WebView |
| `android_mipmap_mdpi` | `android/app/src/main/res/mipmap-mdpi/ic_launcher.png` | 48x48 PNG | Android Launcher icon (Standard) |
| `android_mipmap_hdpi` | `android/app/src/main/res/mipmap-hdpi/ic_launcher.png` | 72x72 PNG | Android Launcher icon (HD) |
| `android_mipmap_xhdpi` | `android/app/src/main/res/mipmap-xhdpi/ic_launcher.png` | 96x96 PNG | Android Launcher icon (X-HD) |
| `android_mipmap_xxhdpi`| `android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png` | 144x144 PNG | Android Launcher icon (XX-HD) |
| `android_mipmap_xxxhdpi`| `android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png` | 192x192 PNG | Android Launcher icon (XXX-HD) |

### 3. Automated Management & Verification
To verify all assets are present, valid, and correctly sized:
```bash
python tools/branding_assets_manager.py
```
To automatically regenerate and sync all derivative assets from the canonical masters:
```bash
python tools/branding_assets_manager.py --sync
```

---

## Part 2: High-Converting Advertising Slogans (۱۰ شعار تبلیغاتی فارسی و ۱۰ شعار انگلیسی)

طراحی شده با کلمات وزین، جذاب، روان و عامیانه (بدون لودگی) برای جلب اعتماد معامله‌گران و ترغیب به تهیه اشتراک:

### ۱۰ شعار تبلیغاتی فارسی (FA - بازار ایران و کاربران فارسی‌زبان)
1. **«بازار احساس حالیش نمیشه؛ با مغز سرد ترید کن، نه با استرس.»**  
   *(تاکید بر تصمیم‌گیری عقلانی و رهایی از هیجان)*
2. **«چارت رو ببند، خیالت راحت؛ دیده‌بان هوشمند حواسش به همه‌چی هست.»**  
   *(آرامش خاطر، کاهش پای چارت نشستن و ذخیره زمان)*
3. **«دیگه لازم نیست پای چارت چشم بذاری؛ سیگنال منطقی، سود بی‌دردسر.»**  
   *(کاهش خستگی مفرط و استرس‌های روزمره تریدرها)*
4. **«ترید شانسی نیست، حساب‌کتابه؛ هوش مصنوعی رو بیار پشت فرمون حسابت.»**  
   *(تاکید بر ماهیت علمی و محاسباتی در برابر قمار و شانس)*
5. **«با استرس سود نمیکنی؛ به آمار اعتماد کن، نه حدس و گمان.»**  
   *(تقابل داده‌محوری و دیسیپلین در برابر شایعات کانال‌ها)*
6. **«وقتی همه گیج میشن، آی‌بی‌او مثل قطب‌نما مسیر رو نشون میده.»**  
   *(تاب‌آوری و شفافیت در نوسانات شدید بازار)*
7. **«یه اشتراک، یه دنیا ابزار؛ معامله‌گری حرفه‌ای بدون سردرد.»**  
   *(ارزش بالای خرید اشتراک نسبت به هزینه آن)*
8. **«فرصت‌های بازار منتظر نمیمونن؛ زودتر از بقیه توی موج باش.»**  
   *(سرعت اسکنر مولتی‌اکسچنج و شکار موقعیت‌های ناب)*
9. **«از زیان‌های یهویی خسته شدی؟ با نظم و استراتژی هوشمند معامله کن.»**  
   *(حل بزرگ‌ترین دغدغه تریدرها: جلوگیری از دراودان و کال مارجین)*
10. **«سرمایت باارزشه؛ کار رو بسپار به هوشی که خستگی نمیشناسه.»**  
    *(دعوت مستقیم به اشتراک و حفظ سرمایه)*

---

### 10 High-Converting English Slogans (EN - Global Traders)
1. **"Stop staring at charts. Let cold logic take the wheel."**  
   *(Instant relief from screen fatigue and decision overload)*
2. **"Trading without emotions isn't a dream. It's your new edge."**  
   *(Highlights psychological discipline backed by AI)*
3. **"Markets don't sleep. Neither does your AI trading partner."**  
   *(24/7 continuous multi-exchange vigilance)*
4. **"Cut the noise. Catch the wave before the crowd wakes up."**  
   *(Speed and institutional early-detection advantage)*
5. **"Smart data over gut feeling. Every single trade."**  
   *(Builds trust in quantitative analytics)*
6. **"Trade like an institution without hiring a hedge fund."**  
   *(Democratizes institutional tools for retail traders)*
7. **"Less screen time, cleaner setups, zero panic."**  
   *(Colloquial, lifestyle-oriented trader aspiration)*
8. **"Your capital deserves better than guesswork. Subscribe to precision."**  
   *(Direct and compelling call to subscribe)*
9. **"Catch real market confluence while everyone else chases candles."**  
   *(Highlights multi-indicator confluence architecture)*
10. **"One smart subscription. Multi-exchange power unlocked."**  
    *(Clear value proposition of unified connectivity)*
