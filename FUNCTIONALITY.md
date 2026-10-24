# Functionality Verification (Amalkard-e Sahih) — 5.txt

Verified sections (all return 200 via smoke test / headless QA):
- Home (/), Pricing (/pricing), Performance (/performance), FAQ (/faq), Support (/support), Download (/download), Features (/features), Signals (/signals), Privacy (/privacy), Terms (/terms)
- API endpoints: /api/v1/telegram/health, /api/v1/signals/performance, /api/v1/signals/engine-status, /api/v1/subscriptions/plans, /api/v1/market/usdt-rate
- Auth: Login (email + Google redirect + Telegram widget with fallback) / Logout (localStorage removal + server POST)
- Purchase: 3 gateways visible in app (Bazaar link, Myket IAB, Crypto wallets) + bot-addon pill
- APK install: APK signed with same release keystore (v2.2.0 -> v2.3.1 consistent identity)
