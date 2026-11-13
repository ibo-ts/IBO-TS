# Managed Authentication — evidence-based preflight

Status: architecture only; no provider account, OAuth application, live callback,
production secret, payment record, or current login flow has been changed.

## Current IBO-TS boundary

- Internal authority: `backend/core/vault/models.py` (`User`, subscriptions,
  vault credentials, Telegram links), existing JWT in `backend/core/auth_utils.py`.
- Existing clients: PWA `backend/static/js/app.js`, Android WebView
  `android/app/src/main/java/com/ibots/trading/MainActivity.java`.
- Existing providers: email/password + OTP, Google GIS/OAuth, Telegram login.
- Business authority remains IBO-TS: subscription/payment verification,
  entitlements, exchange credentials, admin roles and trading authorization.

## Provider comparison (current official evidence)

| Provider | Evidence | Assessment |
|---|---|---|
| Auth0 | Free tier advertises up to 25,000 MAU and unlimited social connections, but Auth0 documents access restrictions for Iran requiring an applicable US-government license/exemption. | Do not select for Iranian users without verified legal eligibility/exemption. |
| Clerk | Hobby tier advertises 50,000 MRU and up to 3 social connections; production branding/features and provider breadth vary by tier. | Good UX, but regional/legal eligibility and WebView behavior require verification. |
| Supabase Auth | Official docs list social/OIDC methods; free tier lists 50,000 MAU, social OAuth and custom SMTP. Auth/data can be hosted in a selected AWS region. | Best initial technical candidate if dashboard access, terms, and Iran availability are confirmed by owner. |
| Firebase Auth | Official docs list email/social providers and a 3,000 DAU Spark limit; Identity Platform changes limits/pricing and may require Blaze for production features. | Strong Android ecosystem; Google dependency and regional/provider delivery must be verified. |

No provider is marked production-ready from documentation alone. “Available
region” is not proof that an Iranian user can legally or reliably use every
OAuth provider.

## Proposed safe architecture

1. Add a small provider adapter that validates issuer, audience, signature/JWKS,
   expiry, nonce/state and PKCE; no provider logic in business routes.
2. Add an additive identity-link table keyed by `(issuer, subject)` to preserve
   the existing internal `User.id`; never merge accounts by email alone.
3. Keep the current JWT/login flow as fallback until staging tests pass.
4. Exchange a verified provider identity for an internal IBO-TS session; all
   subscription, payment, vault, admin and trading checks continue using the
   internal user ID and existing authorization dependencies.
5. Add provider webhooks only after signature/replay requirements and a real
   provider credential are supplied. Webhooks cannot grant subscriptions.

## Owner actions required before live integration

- Choose/confirm the provider after checking legal/regional eligibility.
- Create the provider project/tenant and enable only intended providers.
- Supply client ID(s), issuer URL, JWKS/discovery URL and exact redirect URIs.
- Supply server-side client secret/webhook secret through the deployment secret
  store, never in GitHub, frontend code, Android resources, or chat.
- Confirm domains and callback URLs for `ibo-ts.com`, staging, PWA and Android.
- Confirm SMTP sender/domain and email delivery for OTP/recovery.
- Confirm provider terms, free-tier quota, billing/spend cap and data region.
- Provide a staging test account and approve a feature-flagged migration test.

## Current implementation state

No external action has been performed. No provider account or OAuth credential
has been used. Implementation should begin only after the above values exist;
local adapter contracts and negative-token tests can be written beforehand.
