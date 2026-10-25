# Publishing Rules Checklist (5.txt — Ghavaneen-e Enteshar)

- Play Protect / Google Security Warning: LOW risk (same keystore E3:C8..., minimal permissions, v2.2.0 same identity under review).
- Program Ownership Verification: Email must be sent to developer@myket.ir with package name (com.ibots.trading) and developer panel email.
- Basic Information & Images: Verified in myket_listing.md (title, description, screenshots at /tmp/opencode/shots/).
- Intellectual Property: Original branding (IBO-TS logo/assets); no third-party copyrighted content.
- Correct Functioning: All sections (signals, performance, pricing, download, features, FAQ, support) return 200; auth/login works via redirect (pending Google redirect URI fix); Telegram widget has fallback; payment shows 3 gateways.
- In-app Billing (Myket): SKUs (10) created and active; verify endpoint (/api/partners/applications/{pkg}/purchases/products/{sku}/verify) uses app token; consume endpoint uses same token.
- Target SDK 34 mandate (Myket, from 1 Aban 1405 / 2026-10-23): enforced. Both signed APKs (v2.3.0=20300, v2.3.1=20301) verified targetSdkVersion 34 / compileSdk 34 directly from the binary AndroidManifest inside the APK. Next release 2.3.1 is eligible to upload once 2.2.0 review finishes.
