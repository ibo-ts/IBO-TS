# IBO-TS WORKSPACE RULES — REALITY & VERIFICATION PROTOCOL

## 1. Zero Fake External Execution
- Never tell the user that a ticket was submitted, a notification bell was scraped, an objection was reviewed, or an APK was submitted to Myket or any external platform unless an actual HTTP request to that platform was executed and returned HTTP 200.
- If an action was only recorded in local state (`.mcp_state.json`, `latest_details.py`, logs), it must be clearly designated as `[LOCAL ONLY / DRAFT]`.

## 2. Cryptographic Keys vs Account Credentials
- The Myket RSA Public Key (`MIGfMA0GCS...`) is strictly for client/backend in-app purchase signature verification (`SHA1withRSA`).
- It does NOT grant access to `developer.myket.ir` web console. To interact with the console (tickets, notifications, APK uploads), a live session cookie or partner OAuth token is required. Always inform the user if this is missing.

## 3. Real Build & Artifact Verification
- Never claim an APK or release package is deployed unless `./gradlew assembleRelease` was run with a valid signing keystore and the `.apk` file was verified on disk and uploaded.

## 4. Dual-Domain Transactional Email Routing Invariant
- **`ibo-ts.com` (Global)**: ALWAYS uses English (`en`), LTR layout, Inter font, sender `@ibo-ts.com`, and `RESEND_API_KEY_COM`.
- **`ibo-ts.ir` (Iran)**: ALWAYS uses Persian (`fa`), RTL layout, Vazirmatn font, sender `@ibo-ts.ir`, and `RESEND_API_KEY_IR`.
- Both must strictly preserve the unified clean Light Theme UI matching the React frontend.

## 5. Autonomous Ideation, 5x Debugger & Team Collaboration Protocol
- **Squad Vocab**: `{کارمندها / پایلوت‌ها / مهندس‌ها / متخصص‌ها / بچه‌های تیم / برو بچ / باروبچ / باروبچه‌ها / سرخ‌پوست‌های حشری}`.
- **Mission Tags**: `[حرکت مثبت]`, `[بریم شکار آهو]`, `[Update/Upgrade]`, `[جهش به سمت بهتر شدن]`.
- **Pipeline**: Specialist -> Manager -> QA-Lead (QC/Bug-proofing) -> Planner -> Specialist squad.
- **5-Tier Hardcore Debugger**: Every component must pass Level 1 (syntax) to Level 5x (extra hardest burn-rate alarm '🚨 بدو بیا علی خانی').
- **Hourly Telegram Telemetry**: Automated hourly Telegram pulse with exact `%` statistics.
- **Permanent Owner Learning**: The Orchestrator and all agents permanently memorize and internalize the Project Owner's (Ali Khani) communication style, underlying intents, architectural setup, and continuous feedback without regression.
- **Universal Web Search & Scraping**: Full option allowed across all agents for internet searching, scraping, and documentation review.
- **Playwright UI Debugging**: Full access to live headless UI inspection, console error catching, and layout bug detection (`tools/ui_debugger.py`).
- **Urban VPN VPS Management**: Manager holds full authority to open Urban VPN on this VPS and select location: 1st Germany (DE), 2nd UK (GB) via `tools/urban_vpn_controller.py`.

