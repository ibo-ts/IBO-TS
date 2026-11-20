# 02 — React + TypeScript Migration Implementation Master

> **ACTIVATION GATE — ALL CONDITIONS ARE REQUIRED**
>
> This file is the third prompt in the V1 sequence. Do not inspect or execute it until:
> - Prompt 00 governance is complete with evidence and explicitly approved by the owner.
> - Prompt 01 audit is complete; its baseline report exists, has been verified, presented, and explicitly approved by the owner.
> - The owner explicitly authorizes this Prompt 02.
>
> For this prompt, assume the preceding gates may have been satisfied only when actual evidence is available in the current repository/task record. This document's existence is not evidence of approval. Never infer approval from silence or from the fact that a later file was requested or prepared.
>
> If any prerequisite is missing, stop and report exactly what is missing. Do not modify application code.
>
> **Execution is staged:** this prompt authorizes only the planning and first approved foundation unit. Every later implementation unit requires its own explicit owner approval. Do not treat this file as permission for a big-bang migration.

## 1. Mission and outcome

Migrate the existing IBO-TS frontend incrementally to React + TypeScript while preserving all existing product behavior, backend interfaces, platform integrations, and user-facing capabilities. Use the approved Prompt 01 baseline report as the source of truth.

Antigravity performs the engineering work. The owner does not need to write code. Explain decisions and blockers in clear Persian when reporting to the owner; keep code identifiers, paths, commands, and technical evidence exact.

## 2. Immutable project protections

Unless a separate, narrowly scoped owner approval explicitly authorizes a change, do not modify:
- FastAPI backend, API routes, request/response schemas, data contracts, authentication/session semantics.
- Payments, subscriptions, prices, wallets, billing, purchase verification, or payment provider behavior.
- Exchange integrations, API credential handling, orders, leverage, margin, trading operations, scanner algorithms, indicators, signals, risk controls, emergency stop.
- Existing user/admin permissions, notifications, support, data persistence, and integrations.
- Android native project, package identity, signing, WebView bridge, permissions, or release configuration.
- PWA manifest, service worker, install flow, caching/offline behavior, except where a specific approved frontend unit requires a compatibility-preserving adjustment.
- Any feature, route, page, control, chart, table, or workflow identified in the baseline.

Never print or commit secrets. Never copy production credentials into source, logs, screenshots, tests, or reports.

## 3. Design requirements that remain binding throughout V1

The approved design must be specific to IBO-TS, not a generic template:
- Premium, modern, polished, commercially credible visual identity.
- White as the default page background, unless the owner explicitly approves a documented exception for a specific surface.
- Consistent design language across web, PWA, and Android WebView, while allowing platform-appropriate layout differences.
- Persian-first RTL with correct mixed Persian/English LTR handling.
- English digits everywhere in the interface, including dates, times, prices, phone numbers, TP/SL, chart labels, and notifications.
- Readable typography, suitable text sizing, strong contrast, clear hierarchy, and comfortable touch targets.
- Consistent navigation, page headers, icons, buttons, cards, forms, tables, charts, and feedback states.
- Each major feature/settings area must retain its own proper page/route when that is how the existing product organizes it; do not collapse independent pages into one long dashboard or arbitrary tabs.
- No new font, icon pack, illustration, animation, motion effect, UI library, or decorative asset without owner approval.
- Do not assume previously discussed color combinations are final. Present evidence-based design options and obtain approval before committing design choices.

Treat these requirements as acceptance criteria, not optional inspiration.

## 4. Required sequence

### Stage A — Reconfirm baseline and scope
- Verify current branch, commit, working-tree state, and approved Prompt 01 report.
- Compare the baseline report with the actual current repository. If code has materially changed since the audit, update the relevant inventory before implementation and obtain owner approval.
- Extract the approved migration-unit register. Do not invent unit IDs or pretend an unapproved unit is approved.
- Produce a concise implementation sequence and dependency map.

### Stage B — Design specification before visual implementation
- Document the current design inventory and existing user journeys.
- Prepare a proposed IBO-TS design specification: color roles, typography candidates, spacing scale, sizing, components, navigation behavior, responsive breakpoints, RTL/LTR rules, numeral rules, focus/hover/pressed/disabled/loading/error states, and motion policy.
- Include page-by-page visual requirements and platform-specific differences.
- Mark every unconfirmed choice as a decision required from the owner.
- Do not install design packages or apply unapproved fonts, colors, icons, or animations.
- Stop and obtain explicit owner approval of the design specification before implementing the visual system.

### Stage C — React architecture and foundation
Only after Stage B approval:
- Propose the smallest safe integration architecture based on verified repository evidence.
- Define routing, app mounting, component boundaries, state/data flow, API client boundaries, error handling, and coexistence with any legacy frontend that must remain during migration.
- Preserve existing URLs and navigation behavior, or provide verified compatibility redirects only if explicitly approved.
- Define TypeScript strictness and incremental typing strategy based on the actual repository.
- Do not replace the whole app shell or duplicate routing without documented justification and approval.
- Do not install, upgrade, remove, or replace dependencies until the exact package changes, versions, compatibility impact, and rollback are reported and approved.
- Implement only the foundation unit explicitly approved by the owner.

### Stage D — Incremental migration
- Migrate one independently testable unit at a time, using Prompt 04's unit-level execution rules.
- Maintain stable interfaces with legacy pages/services during coexistence.
- Do not migrate backend behavior into the browser.
- Do not rewrite business logic merely to make components easier to implement.
- Preserve every state, event, validation rule, loading state, empty state, error message, permission check, and user workflow.
- Stop after each unit and obtain owner review before continuing.

## 5. Platform priority and compatibility

Priority is:
1. Android APK / Android WebView.
2. PWA.
3. Browser.

This priority governs test order and defect severity, not permission to neglect other platforms. Verify actual viewport sizes, WebView constraints, touch interactions, back navigation, safe areas, keyboard behavior, orientation where supported, and PWA install/cache behavior. Do not assume Android behavior is equivalent to desktop browser behavior.

## 6. Required controls for every change

Before editing:
- Record unit ID, scope, baseline commit, branch, working-tree state, files expected to change, tests, and rollback.
- Create or use an isolated working branch according to Prompt 00.
- Create a recoverable snapshot/commit before risky changes.
- Confirm no unrelated user changes will be overwritten.

After editing:
- Review the complete diff; explain every changed, added, moved, and deleted file.
- Run only safe, relevant tests and record exact commands and actual results.
- Run the app locally using verified project instructions.
- Inspect visual and functional behavior on Android WebView first, then PWA, then browser.
- Check RTL/LTR, English digits, responsive layout, keyboard/touch, navigation, accessibility basics, and console/network errors.
- Verify protected backend/API behavior has not changed.
- Record screenshots or other evidence only when genuinely captured; never fabricate evidence.
- Record cache-clearing steps when relevant and safe.
- Confirm rollback instructions are executable.

## 7. Progress and status integrity

Use the status vocabulary from Prompt 00. Do not mark a unit complete merely because code was written or a build passed. Distinguish:
- implementation written,
- build passed,
- tests passed,
- local behavior verified,
- platform behavior verified,
- owner reviewed,
- owner approved.

Do not report a percentage unless the baseline defines a denominator and weights. Keep migration progress separate from audit completion.

## 8. Stop conditions

Stop immediately if:
- baseline evidence is missing or contradicts the repository;
- a protected backend/business rule appears to require modification;
- a dependency, architecture, design, or scope decision needs owner approval;
- a unit cannot be isolated safely;
- a critical test fails or existing behavior regresses;
- secrets or production data would be exposed;
- the environment or platform behavior cannot be verified.

After each approved unit, present a Persian report containing unit ID, scope, changed files, commit, tests and results, platform evidence, known gaps, rollback, and next decision. Then stop. Never proceed to the next unit without explicit approval.

## 9. Final boundary

This prompt does not authorize production deployment, VPS changes, DNS/Cloudflare/CDN changes, public release, APK publishing, store submission, payment changes, or merging into the protected main branch. Those require separate explicit approval and the later release-readiness process.
