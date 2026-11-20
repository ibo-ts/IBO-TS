# V1-09 — Non-Functional Quality, Security, and Compatibility Verification

## 1. Purpose

Measure and document non-functional quality for the approved React migration: performance, reliability, security hygiene, privacy, accessibility, and platform compatibility. This is a verification phase, not a blanket authorization to fix or redesign the system.

## 2. Entry gate and authority

Begin only when:
- V1-08 coverage and parity report has been reviewed and explicitly approved by the owner.
- The owner has explicitly authorized V1-09.
- The exact branch, commit, test environment, and permitted test scope are known.

Follow V1-00 governance and all approved V1 constraints. Do not deploy, access production data unnecessarily, run destructive tests, place live orders, initiate real payments, or alter real exchange accounts. Do not make broad code changes. Record defects and request authorization before remediation.

## 3. Test environment and evidence integrity

Before testing, record:
- Commit SHA, branch, worktree status, operating system, runtime and package-manager versions.
- Exact Android WebView/device, browser, and PWA versions used.
- Build mode, relevant non-secret configuration names, network conditions, and test dataset.
- Whether the environment is local, isolated staging, or another explicitly approved non-production environment.

Use synthetic accounts and synthetic or safely anonymized data. Never copy API keys, exchange secrets, passwords, session tokens, payment credentials, personal data, signing keys, or private environment values into reports, screenshots, commits, or logs. Redact sensitive values before saving evidence.

If the only available environment is production, stop and request a safe test environment and explicit owner direction.

## 4. Performance verification

Measure rather than estimate. For each measurement record the device/environment, method, sample count, raw result, and relevant variance.

Evaluate where applicable:
- Initial load and time to usable interaction.
- Route transition and navigation responsiveness.
- JavaScript/CSS/image/font bundle sizes and loading behavior.
- Unnecessary rendering, expensive state updates, and long tasks.
- Chart/table rendering with representative synthetic datasets.
- Memory usage and signs of leaks during repeated navigation.
- API latency as observed by the client, clearly separated from server-side performance.
- Cache behavior, offline behavior, and service-worker update effects.
- Android WebView startup, scrolling, keyboard interaction, and responsiveness on representative devices.

Do not invent universal pass thresholds. Use thresholds only when they exist in an owner-approved specification or documented project requirement. Otherwise report measurements and ask the owner to approve targets.

## 5. Reliability and resilience

Verify applicable behavior for:
- Slow, interrupted, unavailable, and recovered network connections.
- API timeout, rate-limit, unauthorized, forbidden, validation, and server-error responses.
- Retry behavior, duplicate submission prevention, cancellation, and idempotency assumptions.
- Loading, empty, partial, stale, and error states.
- App refresh/restart, route restoration, and safe session-expiry handling.
- PWA cache consistency and update recovery.
- WebView lifecycle and return from external navigation.

Do not simulate failure against live payment, trading, or exchange operations. Use controlled mocks only when clearly labeled as test doubles and never as evidence of live integration parity.

## 6. Security and privacy hygiene

Perform a bounded frontend-focused review of:
- Accidental secrets or credentials in tracked files, build output, source maps, logs, and client bundles.
- Dependency advisories, package provenance where available, lockfile consistency, and known vulnerable packages.
- Unsafe HTML rendering, URL handling, redirect validation, and user-controlled input rendering.
- Client-side authorization assumptions and whether privileged actions are merely hidden in the UI.
- Token/session storage, exposure through logs, browser storage, and logout/expiry behavior.
- WebView JavaScript bridge exposure, allowed origins, external navigation, and permission handling.
- Sensitive information in analytics, telemetry, crash reports, and error messages.
- Source-map and debug-build exposure in the intended release configuration.

A frontend review cannot establish backend security, server authorization correctness, exchange API safety, or payment-provider security. Mark those areas OUT OF SCOPE unless separately and explicitly authorized with suitable evidence.

Do not attempt exploitation against public systems, third-party services, or production. Do not print secret values even when discovered; record only the file/location and secret type with the value redacted. If an exposed credential is found, stop work on that item and report it securely for owner-led rotation.

## 7. Accessibility and localization

Verify:
- Semantic structure, accessible names, form labels, error associations, and status announcements.
- Keyboard-only navigation, visible focus, logical focus order, and modal focus behavior.
- Contrast using measured values where possible.
- Zoom/text scaling, narrow screens, and text expansion.
- Screen-reader behavior on representative supported environments.
- Reduced-motion preferences and absence of motion that blocks essential tasks.
- Persian RTL correctness, English LTR fragments, English digits, punctuation, mixed-direction identifiers, and chart/table readability.

Record exact environments and limitations. Do not claim complete accessibility certification from automated scans alone.

## 8. Compatibility matrix

Maintain separate results for:
- Android APK/WebView on the approved device and WebView versions.
- Installed PWA on approved Android/browser combinations.
- Desktop/mobile browser combinations included in the approved support scope.

For each row record version, device/viewport, test IDs, PASS/FAIL/BLOCKED/NOT_TESTED, evidence, and known limitations. Do not claim support for untested platforms.

## 9. Defect handling

Classify each finding as Critical, High, Medium, Low, or Informational, with rationale and reproducible steps. Record affected platforms, impact, evidence, and suggested owner decision.

Do not silently patch defects in this phase. Do not lower severity to achieve a pass. Any remediation must be separately authorized and followed by regression tests.

## 10. Deliverable

Create an append-only report at:

`Prompt/V1/REPORTS/09_NON_FUNCTIONAL_QUALITY_AND_SECURITY_VERIFICATION.md`

Include:
1. Entry-gate approvals and exact tested commit.
2. Environment and test-data description.
3. Performance measurements and methods.
4. Reliability/resilience results.
5. Security/privacy findings and explicit scope limitations.
6. Accessibility/localization results.
7. Platform compatibility matrix.
8. Defect register and recommended priorities.
9. Test commands, exit codes, evidence references, and untested areas.
10. Overall assessment without hiding blockers.

## 11. Stop condition

Stop after the report. Do not perform broad fixes, upgrade dependencies, change security policy, package release artifacts, upload, merge, or deploy. Wait for explicit owner review and authorization for the next phase.
