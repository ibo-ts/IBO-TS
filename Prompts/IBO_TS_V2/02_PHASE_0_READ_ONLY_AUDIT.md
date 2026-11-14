# PHASE 0 — READ-ONLY BASELINE AND IMPACT AUDIT

## Objective

Establish the verified current state before any V2 implementation. This phase is strictly read-only: do not edit application files, configuration, DNS, data, tests, or deployment settings.

## Required audit

1. Read root and local repository instructions.
2. Inspect branch, working tree, latest commits, and existing uncommitted changes.
3. Inventory user-facing pages, routes, components, shared CSS/JS, backend services, PWA and Android WebView entry points.
4. Inventory existing features and their current behavior. Identify dependencies and shared components.
5. Collect reproducible bugs outside the protected trading-analysis domain. Record steps, expected/actual behavior, logs, and likely root cause.
6. Map the design system: fonts, colors, spacing, buttons, forms, navigation, cards, dialogs, responsive breakpoints, RTL/LTR behavior, accessibility.
7. Map language behavior: hard-coded strings, locale resources, date/number formatting, language persistence, direction switching, and missing translations.
8. Map all transactional email triggers, templates, sender identities, delivery functions, retry/failure handling, secrets, DNS dependencies, and current provider fallbacks.
9. Identify every protected trading-analysis file and interface. Establish how V2 changes can avoid them.
10. Produce a file-by-file impact matrix and phased implementation plan.

## Email-specific evidence to verify

The repository currently contains:
- `backend/core/direct_mailer.py`
- `backend/core/email_service.py`
- `backend/core/email_templates.py`
- `.github/scripts/mail_dns.py`
- `.github/workflows/mail-dns-setup.yml`

The current code appears to include direct-to-MX delivery, a Brevo API path, optional SMTP relay, and a Havito-related DNS workflow. Verify current call sites, active configuration, and runtime usage; do not assume every path is enabled or successful.

The DNS script appears capable of deleting MX records that do not match its configured provider. Do not run it. Do not change DNS in this audit.

## Deliverables

- Current-state architecture map.
- Existing-feature inventory.
- Bug list with reproducible evidence and severity.
- UI/UX and accessibility audit.
- Multilingual readiness audit.
- Outbound-email flow and DNS dependency map.
- Protected-domain boundary list.
- Proposed file-by-file changes and regression tests for each phase.
- Explicit list of unknowns and owner decisions required.

## Acceptance gate

No files or external settings changed. Findings are evidence-based and the owner can review the proposed plan before implementation begins.
