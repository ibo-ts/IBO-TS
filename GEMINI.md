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

