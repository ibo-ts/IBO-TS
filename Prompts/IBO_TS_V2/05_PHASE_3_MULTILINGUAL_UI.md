# PHASE 3 — MULTILINGUAL USER INTERFACE

## Objective

Add a maintainable language system, initially Persian and English, across the website/PWA and Android WebView where applicable.

## Requirements

- Audit all user-visible strings and classify static copy, validation, errors, notifications, emails, dates, and dynamic server messages.
- Use a centralized translation-resource approach compatible with the existing stack; do not introduce a heavy framework without justification.
- Add a clear language selector and persist the user's choice using the existing safe preference mechanism.
- Persian must use RTL; English must use LTR. Direction changes must update layout, icons where directional, alignment, and navigation behavior correctly.
- Keep numeric digits English in both locales as the current product convention.
- Localize labels, helper text, validation, errors, empty/loading states, accessibility labels, navigation, and transactional email templates.
- Avoid concatenating translated fragments; use parameterized messages and pluralization rules where required.
- Provide a safe fallback when a translation key is missing. Do not expose raw translation keys to users.
- Ensure language changes do not log the user out, reset forms, alter account state, or affect subscriptions and payments.
- Do not translate or rename API fields, database identifiers, strategy names, signal payload fields, or machine-readable values.
- Do not modify protected trading-analysis files or outputs.

## Acceptance

- Translation coverage report for every in-scope screen.
- Persian RTL and English LTR verified on desktop, mobile, PWA, and Android WebView.
- English digits verified in both languages.
- No missing-key leakage, layout regressions, or changes to business/trading behavior.
