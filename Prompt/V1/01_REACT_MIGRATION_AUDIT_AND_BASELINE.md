# 01 — React Migration Audit and Baseline

> **MANDATORY EXECUTION GATE — READ THIS FIRST**
>
> Do not open, read, inspect, parse, summarize, or execute any later prompt file in `Prompt/V1/` while this prompt is active.
>
> The preceding prompt, `00_V1_EXECUTION_GOVERNANCE.md`, must first be completed to **100% of its stated requirements**, with verifiable evidence for every applicable requirement. A statement such as “done”, a checklist marked complete without evidence, or an unverified progress percentage is not sufficient.
>
> After completing Prompt 00, stop and present the complete evidence-based report to the project owner. **Do not proceed to this prompt's work until the owner explicitly approves Prompt 00.** Approval must be an unambiguous, direct confirmation from the owner; silence, an implied approval, or an approval for another task does not count.
>
> If Prompt 00 is not yet 100% complete and explicitly approved, STOP. Do not inspect this prompt's remaining instructions or any later prompt file. Do not begin React migration work. Report the exact unmet requirements and wait.
>
> This gate restricts access to *later prompt files*. It does not prohibit reading the project's source files when this prompt is legitimately activated after the gate is satisfied.

---

## 1. Purpose

After the mandatory gate above has been satisfied, perform a read-only, evidence-based audit of the existing IBO-TS frontend and produce a migration baseline and staged React + TypeScript migration plan.

This prompt is an **audit and planning task only**. It does not authorize implementation, refactoring, package installation, deletion, file movement, backend changes, production changes, deployment, or release.

## 2. Scope and non-negotiable protections

1. Inspect the actual repository state and identify the active frontend entry points, routes/pages, templates, JavaScript/TypeScript assets, styles, charts, forms, shared UI, PWA assets, and Android WebView integration.
2. Treat the existing FastAPI backend and all business logic as protected. Do not alter APIs, authentication, subscriptions, payments, wallets, exchange integrations, trading logic, scanner algorithms, risk controls, or data contracts.
3. Do not remove, replace, or silently redesign any existing feature.
4. Do not assume that a file, framework, dependency, route, or feature exists. Verify every claim against the repository.
5. Do not assume the VPS operating system or runtime. Report only what repository evidence establishes; ask before relying on an unverified environment assumption.
6. Preserve the platform priority: Android APK/WebView first, PWA second, browser experience third.
7. Preserve Persian-first RTL behavior, correct mixed Persian/English rendering, and English digits throughout the product.
8. Do not choose or introduce fonts, icon packs, animation libraries, UI frameworks, or design assets in this audit. Record current usage and list decisions that require owner approval.
9. Do not expose secrets. Never print API keys, tokens, passwords, private credentials, or sensitive environment values in reports or logs.

## 3. Required audit work

Once activated, inspect the source files needed to understand the current frontend. Do not inspect any later prompt files.

Create an evidence-backed inventory covering:

- Frontend entry points and boot sequence.
- Existing pages, routes, navigation, and page-to-page flows.
- Reusable components and duplicated UI patterns.
- Current JavaScript, CSS, HTML, and template structure.
- Existing libraries and package/build configuration, if present.
- API calls and the frontend/backend contract, without changing either.
- Authentication and session handling.
- Forms, validation, error states, and user feedback.
- Charts, tables, dashboards, and data visualizations.
- PWA manifest, service worker, caching, and install behavior, if present.
- Android WebView bridge, navigation, permissions, and APK-specific behavior, if present.
- RTL/LTR, Persian text, English text, and numeral handling.
- Accessibility, responsive behavior, loading states, and failure states.
- Existing tests, test commands, test coverage evidence, and known gaps.
- Build, run, and local verification instructions supported by repository evidence.

For each finding, include the exact repository path and, where practical, the relevant symbol, route, component, or line range. Distinguish verified facts from assumptions and unknowns.

## 4. React migration readiness assessment

Assess the current frontend's readiness for a gradual migration to React + TypeScript. Do not invent a percentage.

Provide:
- A list of migration domains and independently migratable units.
- Dependencies and coupling between units.
- Risks to existing behavior and platform compatibility.
- Which areas can be migrated behind stable interfaces.
- Which areas should remain unchanged until prerequisites are satisfied.
- A recommended migration order with rationale.
- A rollback approach for each proposed migration stage.
- Tests and acceptance criteria required before each stage can be considered complete.

If a numerical progress estimate is requested, define the denominator first (all identified migration units and their weights). Report completed work only when verified in the codebase. Keep “audit/planning completion” separate from “React implementation completion”. Do not count this audit as migrated React code.

## 5. Deliverables

Produce a report in the repository at:

`Prompt/V1/REPORTS/01_REACT_MIGRATION_BASELINE.md`

The report must contain:

1. Audit scope and exact repository revision/branch inspected.
2. Verified frontend inventory.
3. Current architecture summary.
4. React + TypeScript readiness assessment.
5. Migration unit register with stable IDs.
6. Dependency map and recommended sequence.
7. Risks, safeguards, and rollback notes.
8. Test strategy and measurable acceptance criteria.
9. Unknowns and owner decisions required.
10. A clear statement that no application source files were modified.

If the `REPORTS` directory does not exist, create it only as needed to save this report. Do not create any other implementation files.

## 6. Verification and evidence

- Verify that the report accurately reflects the inspected repository revision.
- Do not claim a test was run unless it was actually run; this prompt is read-only, so do not run commands that modify files or environments.
- Do not fabricate screenshots, logs, test results, line references, or completion evidence.
- Record any inspection limitation explicitly.
- Confirm with a repository diff or equivalent evidence that no application source files were changed.

## 7. Stop condition — owner review required

After producing and verifying the baseline report:

1. Set the task status to `READY_FOR_OWNER_REVIEW`.
2. Present the report path, inspected revision, key findings, unresolved questions, and evidence that application source files were not modified.
3. **STOP. Do not implement React components, install dependencies, change build configuration, or proceed to any later prompt.**
4. Wait for the owner's explicit approval and next instruction.

Completion of this prompt does not authorize Prompt 02 or any later prompt. Each subsequent prompt requires its own activation and the applicable owner approval.
