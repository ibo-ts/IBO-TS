# PHASE 4 — OUTBOUND-ONLY TRANSACTIONAL EMAIL

## Objective

Make IBO-TS account and system emails reliably send automatically from approved `@ibo-ts.com` sender identities. The product does not need an inbound mailbox or a user-facing inbox.

## Owner requirements

- Outbound transactional email only.
- No mailbox or inbox for `info@`, `support@`, `auth@`, or other sender identities is required by this feature.
- No IMAP, POP3, inbound mail UI, or inbound mail processing is in scope.
- Candidate sender identities include `auth@ibo-ts.com`, `info@ibo-ts.com`, `support@ibo-ts.com`, and `billing@ibo-ts.com`. Verify and use only the addresses approved by the owner.
- Do not make Brevo, Havito Mail, or another third-party transactional provider a mandatory dependency.
- Do not select or switch a delivery provider without an evidence-based report and explicit owner approval.

## Mandatory read-only inspection

Inspect current implementation and call sites before changing anything:
- `backend/core/direct_mailer.py`
- `backend/core/email_service.py`
- `backend/core/email_templates.py`
- `backend/core/auth_utils.py`
- `backend/api/routes/auth_routes.py`
- password reset, verification, login, signup, billing, subscription, and notification triggers;
- deployment environment variables and existing DNS automation.

The current repository appears to contain direct-to-MX delivery, Brevo API fallback, optional SMTP relay, and a Havito-related DNS workflow. Verify which routes are actually active. Do not duplicate dispatchers or create a second email system.

## Required email events

Trace and support only events that already exist in IBO-TS, such as:
- signup verification / OTP;
- login or security verification when currently implemented;
- password reset / forgot password;
- welcome and account notices;
- payment success/failure and subscription notifications;
- other existing transactional events discovered in the code.

Do not invent new authentication or payment flows as part of email work. Do not change OTP validity, token rules, password policy, login authorization, payment verification, or entitlement logic.

## Delivery architecture requirements

1. Reuse and safely consolidate the existing outbound dispatcher where possible.
2. Keep provider-specific transport behind one small adapter and configuration boundary.
3. Support authenticated SMTP relay or a verified direct-delivery route only after testing the actual VPS/network constraints.
4. Do not assume direct-to-MX delivery works merely because code exists. Verify outbound port 25 access, source IP ownership, reverse DNS/PTR, EHLO identity, STARTTLS behavior, SPF, DKIM, DMARC alignment, recipient acceptance, bounce handling, and real delivery to test mailboxes.
5. Distinguish accepted-by-server from delivered-to-inbox. Do not report success based only on a local log line.
6. Add bounded retries, timeouts, idempotency where appropriate, safe failure handling, and redacted diagnostics. Never log OTPs, reset tokens, passwords, API keys, or full message bodies.
7. Keep delivery failures from breaking registration, login, password reset, payment, or other core request handling. Preserve existing security semantics and provide a safe retry/resend path only if already supported or separately approved.
8. Store transport credentials only in deployment secrets/environment variables, never in Git.
9. Keep email templates branded and responsive. Support Persian RTL and English LTR templates, with English digits in both.
10. Avoid creating a mailbox merely to use a sender identity. A sender identity is an address in the From header; outbound delivery still requires a functioning sending route.

## DNS and provider safety

- Phase 0 must inventory existing MX, SPF, DKIM, DMARC, PTR, and provider settings read-only.
- Do not run `.github/scripts/mail_dns.py` or `.github/workflows/mail-dns-setup.yml` without a separate owner-approved plan. The current script appears to delete MX records that differ from its configured provider.
- Do not delete, replace, or overwrite existing MX/TXT records.
- Do not change Cloudflare records, nameservers, server hostname, reverse DNS, or mail-provider settings without explicit approval after presenting exact proposed record changes and impact.
- If DMARC aggregate reports require a receiving address, do not create an inbox or point reports to an unowned address. Document the choice and ask the owner.
- Do not incur charges or accept provider terms without explicit approval.

## Tests and acceptance

- Unit tests cover sender selection, template rendering, transport success/failure, timeouts, retries, and redaction.
- Integration tests use controlled test recipients and never send to real customers during development.
- Every existing email trigger is mapped to exactly one intended dispatch path; no duplicate sends.
- Signup, OTP verification, login, password reset, and payment/subscription behavior remain unchanged except for the delivery transport explicitly in scope.
- Test Persian RTL and English LTR email rendering, mobile clients, links, and English digits.
- Verify transport evidence separately from inbox placement.
- Confirm no inbound mailbox, IMAP, POP3, or mail inbox feature was added.
- Confirm no DNS/provider change occurred unless separately approved.
- Confirm protected trading-analysis behavior was not touched.

## Final report

List sender identities, existing and selected outbound route, verified DNS/authentication status, exact delivery tests, failure/retry behavior, unresolved provider/network dependencies, files changed, and rollback steps. Never expose secrets.
