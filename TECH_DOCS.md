# Technical Documentation Reference — 5.txt

Myket Developer Knowledge Base:
- https://myket.ir/kb/pages/developer-cd/ (release bundle, upload, commit)
- https://myket.ir/kb/pages/manage-sku-items/ (SKU management)
- https://myket.ir/kb/pages/app-release/ (step-by-step release)
- https://myket.ir/kb/pages/publish_multiple_apk/ (multiple APK notes)

Official docs used for API schema discovery:
- Response fields: skuId, farsiTitle, englishTitle, price, creationDate, isActive
- Create endpoint uses body with these fields (verified via POST code 200)

## Target SDK 34 — Myket mandate (enforced from 1 Aban 1405 / 2026-10-23)

Source: https://myket.ir/kb/pages/target-sdk-34/

Mandatory requirement:
- Any new app or app update must have targetSdkVersion >= 34. Uploads below 34 are rejected.
- Our build: compileSdk 34, targetSdk 34 (android/app/build.gradle).
- Verified inside the signed APK binary manifest (not just source):
  - v2.3.0 (versionCode 20300): minSdk 24, targetSdk 34, platformBuild 34 (Android 14)
  - v2.3.1 (versionCode 20301): minSdk 24, targetSdk 34, platformBuild 34 (Android 14)

Android 14 (API 34) behavior-change audit — no violations:
- No foreground services (no foregroundServiceType needed).
- No runtime-registered receivers (no RECEIVER_EXPORTED/NOT_EXPORTED needed).
- No app-created PendingIntents (Myket BUY_INTENT is consumed, not created).
- No exact alarms (SCHEDULE_EXACT_ALARM not used or requested).
- No media/storage permissions (no READ_MEDIA_*).
- Implicit intents only to external apps via ACTION_VIEW (tg://, market://, https) — allowed.
- Every component with an intent filter declares android:exported explicitly (MainActivity=true).
- WebSettings.setAppCache* not used (AppCache removed in API 34).
- minSdk 24 (above the API 23 installability floor).
- allowBackup=false, cleartext traffic disabled, no non-SDK interface usage.
