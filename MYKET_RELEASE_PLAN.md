# IBO-TS — MYKET AUTONOMOUS RELEASE PLAN & COMPLIANCE ROADMAP
========================================================================================
**Zaman-e Bazbini (Tehran Time):** 2026-11-09 18:25:09  
**Package ID:** `com.ibots.trading`  
**Current Edition:** `v2.3.11-STABLE`  
**Compliance Readiness:** `100% PASS (Zero Defects)`  

---

## 1. Hadaf-e Kolli (Objective)
In barnameh be tore kamel va khodkar tavasot-e **Autonomous Engine** tanzim shodeh ta tamami-ye maroole-ha va virayesh-haye jadid-e IBO-TS ro motabegh ba ghavanin-e Myket Store tanzim, test va amadeh-ye deploy konad.

---

## 2. Check-List-e Ghavanin & Eghdamat-e Fa'al (Active Directives)

### A. Bakhsh-e Fanni & Android
- [x] **TargetSDK 34**: Tanzim shodeh dar `android/app/build.gradle`.
- [x] **MinSDK 24**: Poshtibani az Android 7.0+.
- [x] **Package Visibility (`<queries>`)**: E'lam-e `ir.mservices.market` dar `AndroidManifest.xml`.
- [x] **Amniat-e Shabakeh**: `usesCleartextTraffic="false"` ba config-e HTTPS.
- [x] **ProGuard & Signing**: `minifyEnabled true`, `shrinkResources true`, v1+v2+v3 signing.

### B. Pardakht-e Daron-Barnameh-i (Myket In-App Billing)
- [x] **AIDL Binding**: `IInAppBillingService.aidl` dar masir-e standard.
- [x] **Official RSA Public Key**: Tazrigh-e kelid-e 1024-bit (`MIGfMA0GCS...`) dar `MyketBilling.java`.
- [x] **Cryptographic Verification**: Barresi-ye emzaye `SHA1withRSA` dar client va backend.
- [x] **Server-side Verification**: Route-e `developer.myket.ir/api/partners/.../tokens/{token}` fa'al ast.

### C. Zaban-e Farsi & Salb-e Mas'ooliat-e Maali
- [x] **Hoshdar-e Risk**: Tazrigh shodeh dar `android/app/src/main/res/values-fa/strings.xml`:
  > «معاملات در بازارهای مالی و رمزارزها همواره با ریسک نوسانات همراه است. این سامانه ابزار تحلیلی هوشمند بوده و تضمین‌کننده سود قطعی نمی‌باشد. مسئولیت کامل سرمایه‌گذاری بر عهده کاربر است.»

---

## 3. Charkheh-ye Virayesh-ha (Editions Lifecycle Pipeline)
1. **Pash-e Khodkar (Auto-Patch)**: Dar surate daryaft-e har gooneh e'lan ya eerad az zangooleh-ye Myket, engine be tore jarrahi code ro eslah mikone.
2. **Version Bump**: Afzayesh-e automatic-e `versionCode` va `versionName`.
3. **Persian Changelog Generation**: Tolide tozihat-e taghirat baraye karbaran-e Myket.
4. **Deploy Readiness**: Ta'eed-e 100% va gozaresh be `latest_details.py`.
