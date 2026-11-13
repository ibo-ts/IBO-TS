# MASTER PROMPT — IBO-TS Managed Authentication & Social Login Integration

## Mission

Design and implement a provider-managed authentication system for IBO-TS using an external hosted identity platform wherever practical. The desired experience is comparable to the Kilo Code sign-in page: a polished sign-in/sign-up experience with a broad, configurable collection of one-click identity providers, centrally managed from the provider dashboard.

The platform must integrate cleanly with every existing IBO-TS application, user record, subscription plan, payment route, entitlement and administrative system. Delegate identity verification, social-login protocols, credential handling and session lifecycle to the managed provider while preserving IBO-TS as the authority for customers, subscriptions, payments, permissions, trading access and business rules.

This is a separate workstream. Do not mix it with Market Memory implementation.

## Mandatory inspection before editing

1. Read the repository root AGENTS.md and all applicable local instructions.
2. Inspect the current branch and working tree. Do not switch branches or overwrite uncommitted work.
3. Map the complete current lifecycle: registration, login, logout, password reset, email/OTP verification, Google callback if present, user model, internal IDs, roles, access/refresh tokens, admin authorization and all frontend/API/PWA/Android entry points.
4. Trace every system that trusts the current user ID, session, token, email, role, subscription or entitlement.
5. Trace all payment providers and subscription plans. Treat these as business-critical and authoritative.
6. Produce an architecture map with verified file paths, functions, routes, models and integration points before editing.
7. Verify current pricing, free-tier limits, supported identity providers, regional restrictions, data residency, quotas and production terms from official documentation. Do not rely on old marketing claims.
8. Compare suitable managed providers, including Auth0, Clerk, Supabase Auth and Firebase Authentication, plus credible alternatives. Do not preselect one merely because it was mentioned earlier.

## Core architecture

Use a managed identity provider as the authentication authority, while retaining an internal IBO-TS user/account layer.

The provider is responsible for authenticating users, OAuth/OIDC flows, callback handling, password credentials where enabled, email verification/recovery, MFA/passkeys/passwordless where supported, and identity/session token lifecycle.

IBO-TS remains authoritative for:
- stable internal customer/user ID and application profile;
- subscription plans, purchases, invoices, payment verification, renewal, expiry and entitlements;
- exchange connections and encrypted exchange credentials;
- trading permissions, risk limits, bot access and emergency-stop controls;
- admin roles, staff permissions, audit records and application-specific account states.

Never use identity-provider metadata or client-submitted claims as the source of truth for payment, subscription, trading, admin or entitlement decisions.

## Provider selection matrix

Compare at least:
- breadth of social and enterprise identity providers, and whether each is included in the free tier;
- free monthly active user/retained-user limits and other quotas;
- custom domain and branded hosted login;
- OIDC/OAuth, PKCE, web, SPA/PWA, Android WebView and native Android support;
- FastAPI/Python backend integration;
- account linking and duplicate-account handling;
- MFA, passkeys, passwordless and recovery;
- sessions, refresh, revocation, logout and webhooks;
- exportability, migration and vendor lock-in;
- data residency, privacy, security certifications and data-processing terms;
- availability and practical accessibility for IBO-TS users in Iran;
- price after free limits and risk of unexpected cost growth.

Do not claim a provider is accessible or reliable from Iran without evidence. Check country eligibility, sanctions, payment, phone/email delivery, IP, DNS and callback restrictions. Do not bypass provider restrictions. If a provider cannot lawfully or reliably serve the intended users, document the limitation and recommend a compliant alternative.

Choose only after documenting evidence and trade-offs. Keep the integration adaptable enough to reduce future migration cost.

## Required integration boundary

Keep provider-specific SDK calls, issuer URLs and token formats inside a small integration layer. Implement the necessary provider adapter, callback/token verification, internal identity mapping, FastAPI session-validation dependency/middleware, account provisioning/linking, logout/revocation, webhook receiver where needed, configuration and redacted diagnostics.

Do not scatter provider-specific logic throughout the application.

### Identity mapping

- Preserve existing IBO-TS internal user IDs wherever possible.
- Map external identity by stable issuer/provider plus subject (iss + sub), not email alone.
- Enforce uniqueness for issuer + subject.
- Support multiple providers linked to one internal account.
- Never automatically merge accounts only because email strings match. Require a secure linking flow proving control of both identities.
- Handle missing, changed, private-relay and unverified email safely.
- Make provisioning and webhook processing idempotent.
- Prevent duplicate users on callback retries.

## Connect all existing IBO-TS systems

Create a verified integration inventory and tests for:
1. Main website login/registration and protected pages.
2. PWA login, refresh, logout and installed-app behavior.
3. Android WebView/APK redirects, deep links, cookies/storage and logout.
4. FastAPI protected endpoints and background/API authorization.
5. User profile and account settings.
6. All subscription durations: 1-week, 1-month, 3-month, 6-month and 1-year.
7. Robot add-on and its separate entitlement wherever implemented.
8. Cafe Bazaar, Myket, cryptocurrency and card-to-card payment flows wherever present.
9. Payment callbacks, verification and entitlement activation.
10. Renewal, expiry, cancellation, refund and admin adjustment.
11. Admin panel and staff permissions.
12. Exchange connections/Vault and customer-owned API-key records.
13. Scanner, signals, dashboard, bot controls, journal and support features requiring authentication.
14. Email templates, verification and account notifications.
15. Every additional subsystem discovered that consumes identity or session state.

Do not make every subsystem call the identity provider directly. Prefer one verified internal identity/session boundary consumed by the rest of IBO-TS.

## Subscription and payment invariants — mandatory

- Do not redesign, rename, delete, reprice or silently migrate plans.
- Do not change prices, currencies, payment SKUs, Bazaar/Myket product identifiers, crypto amounts or payment configuration.
- Login is never proof of payment or an active subscription.
- Identity-provider roles or metadata are never subscription entitlements.
- Never activate a subscription from a frontend redirect alone; retain the existing verified payment-confirmation flow.
- Preserve historical purchases, payment records, renewals, expiry dates, refunds, manual adjustments and internal customer-ID relationships.
- Signing in with a second provider must resolve to the same IBO-TS account only after secure account linking.
- Enforce strict tenant/customer isolation for subscriptions, exchange credentials, signals, orders and bot controls.
- Provider outages must not corrupt subscription data or payment processing.
- Do not change trading strategy, order execution, risk controls or exchange behavior.

## Security requirements

- Use authorization-code flow with PKCE for public clients where applicable.
- Validate token signature through provider JWKS and validate issuer, audience, expiry, not-before and authorized client as applicable.
- Enforce state, nonce and exact registered redirect URIs.
- Reject unsigned, expired, wrong-issuer or wrong-audience tokens.
- Never trust browser-supplied user IDs, roles, email-verification flags or entitlements.
- Keep client secrets and signing secrets server-side only. Never commit secrets to GitHub, frontend bundles, Android resources, logs or tests.
- Never store exchange API keys or trading secrets in identity-provider metadata.
- Use secure HttpOnly SameSite cookies where suitable; assess WebView behavior and CSRF protection.
- Rate-limit login, callback, account-linking and webhook endpoints.
- Verify webhook signatures, timestamps and replay protection.
- Redact tokens, authorization codes, passwords, secrets and personal data from logs.
- Define expiry, refresh, revocation, logout-all-devices and compromised-account procedures.
- Keep admin MFA and privileged access at least as strong as the existing system.

## UI/UX

- Provide polished Persian RTL login and registration consistent with IBO-TS branding.
- Offer a broad configurable collection of buttons only for providers actually supported, configured and tested.
- Follow provider logo and brand guidelines.
- Support existing light/dark contexts.
- Include loading, cancellation, error, retry and account-linking states.
- Keep existing email/password or fallback login during migration when needed for continuity.
- Never display a provider button whose OAuth application or required review is incomplete.

## Migration and backward compatibility

Create a staged migration plan before changing the live login path.

- Inventory users and authentication methods without exposing credentials.
- Preserve internal user IDs and all foreign-key relationships.
- Never export or migrate plaintext passwords.
- Define reauthentication, account linking and secure password-reset paths.
- Preserve verified-email state only when provenance is trustworthy and migration semantics permit it.
- Provide rollback without losing users, payment records or entitlements.
- Test in staging first.
- Do not disable current login until all critical clients and flows pass.
- No destructive schema change without tested backup and rollback.

## Testing and acceptance criteria

Test:
- successful/cancelled login for every configured provider;
- invalid state/nonce, signature, issuer, audience and expired tokens;
- duplicate callbacks and replayed webhooks;
- new-user provisioning and existing-user login;
- safe and unsafe account-linking cases;
- duplicate and unverified emails;
- logout, refresh, expiry, revocation and multiple devices;
- website, PWA and Android WebView return paths;
- every subscription duration and robot add-on entitlement;
- Bazaar, Myket and crypto payment continuity;
- expired, refunded and manually adjusted subscriptions;
- admin authorization and MFA;
- isolation between different customer accounts;
- provider outage and temporary network failure;
- all existing authentication regression tests.

Acceptance requires:
1. One managed authentication integration across all supported clients.
2. A configurable and tested provider-button collection comparable in breadth to Kilo, subject to real provider support and configuration.
3. Existing internal IDs and subscription/payment relationships preserved.
4. Every protected subsystem resolves the correct internal user and enforces current authorization.
5. Login alone cannot grant or extend a subscription.
6. No secrets enter the repository.
7. Trading, scanner and payment behavior remain unchanged.
8. Setup guide, environment-variable template containing names only, callback URL list, deployment checklist, rollback plan and test report are delivered.

## Execution policy

This prompt authorizes repository inspection, architecture design, implementation, tests and documentation only. Work on a dedicated feature branch; do not merge to the default branch.

Do not deploy, restart production, modify live provider dashboards, register OAuth applications, accept paid terms or incur charges without explicit authorization. Do not invent credentials, client IDs, callback domains or provider configuration.

If dashboard access, credentials, regional eligibility, billing or approval is required, complete independent safe work and report the exact user action needed. Do not ask routine questions answerable by repository inspection. If a critical fact cannot be verified, stop that portion and document evidence rather than guessing.

Do not delete or rewrite unrelated files. Do not alter the existing Market Memory prompts. Run tests, inspect the final diff and scan for secrets.

## Required final report

Report selected provider and evidence-based rationale; supported versus actually configured providers; verified free quotas and pricing caveats; regional availability findings; architecture and connected subsystems; files changed and migration steps; exact test commands/results; security review and rollback; external setup actions still required; and explicit confirmation that subscription plans, payment identifiers, historical records and trading behavior were not changed.
