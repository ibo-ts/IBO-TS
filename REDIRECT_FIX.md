# Google OAuth Redirect URI Fix — Required for Login to Work

## Error (verified via curl -L with cookie jar)
- `redirect_uri_mismatch` at `https://accounts.google.com/signin/oauth/error`
- Client ID: `405133586479-tctqagpr8k15a2ldf9covvuq61m2h7p8.apps.googleusercontent.com`

## Required Fix (Google Cloud Console)
1. Go to: https://console.cloud.google.com/apis/credentials
2. Find the OAuth 2.0 Client ID: `405133586479-tctqagpr8k15a2ldf9covvuq61m2h7p8.apps.googleusercontent.com`
3. Click "Edit" (ویرایش)
4. Under "Authorized redirect URIs" (URIهای مجاز تغییر مسیر):
   - Add exactly: `https://ibo-ts.com/api/v1/auth/google/callback`
5. Click Save (ذخیره)
6. Wait 2-5 minutes for propagation.

## Why This Fixes Everything
- `/api/v1/auth/google/start` redirects to `accounts.google.com` with `redirect_uri=https://ibo-ts.com/api/v1/auth/google/callback`
- After user login, Google redirects back to the server endpoint.
- Server sets `ibots_session_jwt` cookie (`HttpOnly`, `Secure`, `SameSite=Lax`).
- The WebView cookie jar (`CookieManager`) already accepts cookies (`setAcceptCookie(true)`) and third-party cookies (`setAcceptThirdPartyCookies(webView, true)`).
- `handleGoogleRedirectReturn()` reads `/session-resolve` and activates the session.
- The popup (`PopupWebViewClient`) now waits `2.5s` before closing to allow cookie finalization.

## What Does NOT Require Console
- Telegram login: widget script (`telegram-widget.js`) loads (`200`); if it fails, `handleTelegramLoginManual()` opens bot link directly.
- Myket IAB: `v2.3.1` APK signed with same cert (`E3:C8...`); `app/build.gradle` set to `20310`.
- Site (`Pages`) and download (`ibo-ts-trader.apk`) are already `v2.3.0` with updates.

## Status 2026-10-25 (verified live)

- New OAuth client applied to Render env via direct-array PUT (HTTP 200, 40 vars):
  client_id = 405133586479-8qjqke16o1hn2a1208u03dma3khdhnk2.apps.googleusercontent.com
- Deploy dep-dbeqranb9u1s73al1hh0 reached `live`.
- `GET https://ibo-ts.com/api/v1/auth/google/config` now returns the new client_id (old tctqagpr... gone).
- `GET https://ibo-ts.com/api/v1/auth/google/start` → 302 to accounts.google.com with
  redirect_uri=https://ibo-ts.com/api/v1/auth/google/callback, state+PKCE cookies set.
- Following the redirect: Google now returns **redirect_uri_mismatch** (NOT deleted_client).
  The client is valid; only the redirect URI is missing in the client config.

### Remaining action (Google Cloud Console — client owner only)
1. Open https://console.cloud.google.com/apis/credentials
2. OAuth 2.0 Client IDs → the client ending `8qjqke16o1hn2a1208u03dma3khdhnk2`
3. Authorized redirect URIs → Add: `https://ibo-ts.com/api/v1/auth/google/callback`
4. Save, wait 1–5 minutes, retest `curl -L https://ibo-ts.com/api/v1/auth/google/start`
