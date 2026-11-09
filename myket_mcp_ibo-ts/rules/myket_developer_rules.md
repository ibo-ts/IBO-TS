# Myket Developer Platform — Comprehensive Rules & Compliance Standards
========================================================================

## 1. Technical & Android SDK Core Requirements
- **Target SDK**: Apps MUST target Android 14 (API level 34) or higher.
- **Minimum SDK**: Minimum supported SDK is set to API 24 (Android 7.0) to ensure modern cryptography and security.
- **Architecture**: APK/AAB must provide full 64-bit architecture support (`arm64-v8a`, `x86_64`).
- **Minification & Shrinking**: Release builds MUST enable R8/ProGuard (`minifyEnabled true`, `shrinkResources true`) to optimize binary size and safeguard proprietary trading algorithms.
- **APK Signing**: Release builds MUST be signed with **v1 (JAR)**, **v2 (Full APK Signature)**, and **v3** schemes for complete compatibility across Iranian Android markets.

## 2. Mandatory In-App Billing (IAP) Policy
- **Digital Goods & Subscriptions**: All subscriptions (Pro, Bot Addon, VIP signals) and digital goods sold within the Android application MUST be processed exclusively through Myket In-App Billing (`IInAppBillingService` / AIDL).
- **Prohibition of External Gateways**: Direct external Iranian IPG gateways (ZarinPal, Shaparak, AsanPardakht, etc.) or cryptocurrency payment buttons inside the APK binary are strictly prohibited by Myket store policy and result in immediate app rejection.
- **Authoritative Server Verification**: Purchase tokens received by the client must be verified server-side against Myket's official verification endpoint:
  `GET https://developer.myket.ir/api/partners/applications/{package_name}/purchases/products/{sku}/tokens/{token}`
- **Purchase Consumption**: After server-side credit is granted, renewable subscriptions and consumables MUST be consumed via:
  `PUT https://developer.myket.ir/api/partners/applications/{package_name}/purchases/products/{sku}/tokens/{token}/consume`

## 3. Package Visibility & Queries (Android 11+)
- Android 11 (API 30) and above enforce package visibility restrictions.
- `AndroidManifest.xml` MUST contain the `<queries>` element:
  ```xml
  <queries>
      <package android:name="ir.mservices.market" />
      <intent>
          <action android:name="ir.mservices.market.InAppBillingService.BIND" />
          <data android:mimeType="*/*" />
      </intent>
  </queries>
  ```
  Failure to include this declaration will prevent binding to Myket's billing service, causing payment failures.

## 4. Permissions Policy & Principle of Least Privilege
- **Mandatory Permissions**:
  - `android.permission.INTERNET`: For secure API communication.
  - `android.permission.ACCESS_NETWORK_STATE`: For checking network connectivity.
  - `ir.mservices.market.BILLING`: For Myket in-app purchases.
- **Strictly Forbidden Permissions** (Triggers immediate Myket rejection):
  - `android.permission.READ_SMS` / `RECEIVE_SMS`
  - `android.permission.READ_CONTACTS`
  - `android.permission.CAMERA` / `RECORD_AUDIO`
  - `android.permission.ACCESS_FINE_LOCATION`
  - `android.permission.REQUEST_INSTALL_PACKAGES`
  - `android.permission.SYSTEM_ALERT_WINDOW`

## 5. Security & Google Play Protect Compliance
- **Cleartext Traffic**: Must be disabled (`android:usesCleartextTraffic="false"`). All network communications must use HTTPS with valid TLS certificates.
- **Network Security Config**: Must restrict plain-text traffic and enforce system CA validation (`@xml/network_security_config`).
- **Backup & Native Code**: `android:allowBackup="false"` to prevent local database credential leakage.
- **Malware & Play Protect Zero-Tolerance**: Zero unverified third-party analytics SDKs, spyware, or ad fraud libraries.

## 6. Financial, Trading & Cryptocurrency Specific Policies
- **Risk Disclaimer**: All trading, crypto scanner, and algorithmic signal apps must include explicit, unambiguous financial risk warnings in Persian:
  > «معاملات در بازارهای مالی و رمزارزها همواره با ریسک نوسانات همراه است. این سامانه ابزار تحلیلی هوشمند بوده و تضمین‌کننده سود قطعی نمی‌باشد. مسئولیت کامل سرمایه‌گذاری بر عهده کاربر است.»
- **No Guaranteed Profit Claims**: Any promotional text claiming "سود تضمینی", "بدون ریسک", or "سیگنال ۱۰۰٪ قطعی" will cause immediate rejection.
- **Transparent Pricing**: Subscription fees, duration, and feature access must be clearly outlined before the user initiates payment.

## 7. Reviewer Objections (Notification Bell) Remediation Protocol
When an objection appears in the Myket Developer Console notification bell:
1. Extract objection text, categorized by domain (Technical, IAP, Permission, Disclaimer, Security).
2. Trace the exact source file in `android/` or `backend/`.
3. Apply standard atomic patch preserving coding standards.
4. Re-run compliance audit to ensure score is 100%.
5. Generate update release note and notify developer.

