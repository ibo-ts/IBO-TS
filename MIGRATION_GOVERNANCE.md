# IBO-TS — Migration Governance & Product Architecture Rules

**Status:** Mandatory project policy  
**Repository:** `irancoincfb-star/IBO-TS`  
**Default branch:** `main`  
**Owner approval:** Required for every protected change described below.

This document is the source of truth for AI agents, IDE agents, developers, automation, and contributors working on IBO-TS. Read it before inspecting, planning, editing, generating, refactoring, testing, or deploying project code. If another prompt or task conflicts with this document, stop and ask the project owner which instruction takes precedence.

---

## 1. Mission: improve the architecture without changing the product

The objective is to evolve IBO-TS into a polished, premium, commercially credible, maintainable, responsive, multi-platform product while preserving the product that already exists.

The target is **architectural and visual modernization**, not an unrequested product rewrite.

- Preserve the existing product's capabilities, workflows, business rules, integrations, data, API contracts, and user-facing outcomes.
- Improve code organization, consistency, accessibility, responsiveness, performance, maintainability, and visual quality.
- Establish one recognizable IBO-TS design language across the public website, authentication, subscription and payment flows, trading dashboard, admin areas, PWA, and Android application.
- A shared visual identity does not require every screen to have identical geometry. Adapt layouts to screen size and platform while retaining consistent brand tokens, typography, spacing, components, iconography, interaction patterns, and behavior.
- Do not claim that a migration is complete until the relevant tests and acceptance checks pass.

## 2. Non-negotiable safety rules

### 2.1 No unauthorized product or behavior changes

Without explicit, informed approval from the project owner, an agent or developer MUST NOT:

- Remove, hide, disable, replace, rename, or weaken an existing feature.
- Change business logic, trading logic, scanner calculations, risk rules, order behavior, leverage/margin behavior, subscription entitlements, pricing, payment flows, authentication, authorization, or account behavior.
- Change, remove, or repurpose API endpoints, request/response schemas, database tables/columns, stored data, environment variables, integrations, exchange connections, or background jobs.
- Change production configuration, deployment topology, DNS, secrets, credentials, or data-retention behavior.
- Delete files, directories, dependencies, migrations, tests, assets, or documentation merely because they appear unused.
- Perform broad formatting, mass renaming, dependency upgrades, or unrelated refactoring as part of a UI task.
- Replace a working implementation with a mock, placeholder, static sample, demo, or hard-coded response.

If a requested UI improvement appears to require a behavior or data-contract change, stop at the boundary, explain the dependency and impact, and request approval before proceeding.

### 2.2 Protected-change approval gate

The following require explicit owner approval **before implementation**:

1. Feature removal or feature behavior changes.
2. Business logic, trading, scanner, risk, payment, subscription, authentication, authorization, or data-model changes.
3. API contract changes or breaking changes to integrations.
4. Database schema/data migrations or destructive data operations.
5. Production deployment, release cutover, or changes that could interrupt service.
6. Replacing the current frontend or changing the application architecture in a way that affects runtime behavior.
7. Any change whose impact cannot be confidently bounded.

A general instruction such as "modernize the UI", "make it professional", "migrate to React", or "fix the dashboard" is **not** approval for any of the above.

For approval requests, provide: current behavior, proposed change, reason, affected files/services/data, compatibility impact, risks, test plan, rollback plan, and exact decision required. Wait for an explicit answer.

### 2.3 Preserve the working version

- Inspect repository state and current branch before editing.
- Never overwrite uncommitted user work.
- Work in a dedicated feature branch for substantial changes; do not commit directly to the production branch unless the owner explicitly asks.
- Make small, reviewable commits.
- Keep the current production path operational during migration.
- Prefer parallel implementation and gradual cutover over a big-bang rewrite.
- Back up or otherwise preserve recoverability before any approved operation that could affect data or production.
- Never claim a backup exists unless its creation and location have been verified.
- Provide a rollback procedure for every material migration step.

## 3. Target architecture — proposed direction, not permission for a blind rewrite

The intended frontend direction is:

- **React + TypeScript** as the primary frontend application stack.
- A shared, documented **IBO-TS Design System** and reusable component library.
- Tailwind CSS or another explicitly selected styling foundation, configured consistently.
- Shared design tokens for color, typography, spacing, radii, shadows, elevation, motion, breakpoints, and component states.
- **PWA** support for the web application.
- Evaluate **Capacitor** for packaging the shared React web application as Android/iOS apps where suitable.
- Preserve the existing **Python + FastAPI** backend and its contracts unless a separately approved backend change is authorized.
- Keep existing scanner, trading, exchange, payment, subscription, authentication, and administration services intact during frontend modernization.

This is a target direction only. First inspect the actual repository, build system, dependencies, current Android wrapper, runtime constraints, and existing UI. Do not assume the project already uses a framework or that every screen can be migrated without compatibility work.

Do not introduce React Native/Expo, a second frontend stack, or duplicate implementations unless a documented technical assessment demonstrates a real need and the owner approves the direction.

## 4. IBO-TS Design System and visual quality

The experience must look and behave like one intentional, premium commercial product—not a collection of unrelated pages or generic student/demo templates.

Establish and document:

- Brand foundations: logo use, color palette, typography, icon style, illustration/photo direction, and visual tone.
- Design tokens with light/dark theme behavior where the product supports both.
- Shared components: buttons, fields, password/API-key fields, cards, tables, charts, badges, dialogs, alerts, navigation, breadcrumbs, empty states, loading states, and error states.
- Interaction standards: hover, focus, pressed, disabled, selected, loading, validation, confirmation, and feedback states.
- Responsive rules for small phones, large phones, tablets, laptops, and wide desktop displays.
- Accessibility: keyboard operation, visible focus, semantic structure, sufficient contrast, readable type, and screen-reader labels.
- Motion standards: purposeful, restrained, performant transitions; respect reduced-motion preferences.
- RTL/Persian layout support and correct mixed Persian/English text handling.
- Use English digits in the product UI wherever required by the existing IBO-TS product specification; do not introduce Persian digits inconsistently.

A component should have one canonical implementation and documented variants. Do not create slightly different copies of the same button, card, modal, or form across pages.

## 5. Navigation and page architecture — no hash-scroll pseudo-pages

The product must use clear information architecture and real, addressable page destinations.

### 5.1 Settings must be one coherent navigation category

The trading dashboard must not expose several unrelated top-level buttons such as "Profile Settings", "Trading Robot Settings", and "Dashboard Settings" as if they were separate competing navigation systems.

Instead:

- Create one clearly named **Settings** category in the appropriate dashboard navigation.
- Inside Settings, provide a well-organized settings index or sub-navigation with distinct entries, for example:
  - Profile & Account
  - Trading Robot
  - Dashboard Preferences
  - Notifications
  - Security & API Connections
  - Other settings only where supported by existing product capabilities.
- Keep each category's purpose clear. Do not merge settings that control different domains merely to reduce the number of pages.
- Preserve all existing settings and controls; reorganize their presentation, not their underlying behavior, unless separately approved.

### 5.2 Each meaningful destination must be a real page

When the owner requests a dedicated page, implement a real route and page-level layout—not a fake page made by scrolling to a section.

- Selecting a settings entry should navigate to its own meaningful URL/route and render its own page.
- Do not use URL hashes such as `#profile`, `#robot-settings`, or `#dashboard-settings` as a substitute for page routing when the requested result is a separate page.
- Do not implement a menu of buttons that all jump down the same long page.
- Do not put every settings screen into one giant page with hidden sections, anchor scrolling, or tab-like fragments when the intended information architecture calls for separate pages.
- Use the routing solution appropriate to the inspected stack. If React is adopted, select and configure a proper router; do not invent routes before inspecting the existing application.
- Support direct navigation, browser back/forward, refresh on a nested route, appropriate page titles, and sensible not-found handling.
- Preserve authorization and access restrictions for every route. A route must not expose a page or action to a user who is not entitled to it.
- Shared shell elements (brand header, sidebar/navigation, breadcrumbs, footer where applicable) should remain consistent, while each destination has a focused page body.

### 5.3 Modals are for the right jobs

Use a modal/dialog for a short contextual task that does not need a full destination, such as a confirmation or a compact one-step action. Do not use modals as a substitute for substantial settings pages, complex forms, detailed configuration workflows, or full management areas.

Use a drawer only where it is a deliberate responsive/navigation pattern—not as an excuse to collapse every destination into one screen.

### 5.4 Avoid navigation clutter

- Keep primary navigation focused on major product areas.
- Group related destinations under clear categories.
- Avoid duplicate controls that lead to the same destination.
- Avoid unexplained labels and overlapping settings categories.
- Do not invent new top-level sections merely to expose every small control.
- Before changing navigation, inventory current destinations and map each existing action to its new location.

## 6. Responsive and multi-platform consistency

- Web and Android should be recognizable as the same IBO-TS product at first glance.
- Reuse the same design tokens, components, terminology, icons, and interaction logic wherever technically appropriate.
- Adapt navigation and layout to available screen space; do not simply shrink desktop screens onto phones.
- Preserve important mobile workflows and touch usability.
- Test charts, tables, forms, authentication, navigation, keyboard behavior, WebView behavior, and device-specific integrations on real target environments where possible.
- Document any platform-specific differences instead of silently allowing visual or functional drift.
- Do not promise identical rendering on every browser/device; verify supported environments and document known limitations.

## 7. Required AI-agent organization: roles, skills, hooks, tools, and tasks

Agents must use explicit responsibilities and boundaries. The exact configuration format and supported hook names depend on the installed IDE/agent framework; inspect the actual environment and its official documentation before creating framework-specific configuration. Do not invent unsupported hook names or pretend that a Markdown policy automatically registers executable hooks.

### 7.1 Roles

Recommended roles:

1. **Orchestrator / Project Lead** — reads this policy, decomposes work, assigns bounded tasks, checks dependencies, prevents conflicting edits, and enforces approval gates. It does not bypass owner approval.
2. **Repository Auditor** — maps current pages, routes, features, APIs, data flows, dependencies, and tests; read-only by default.
3. **UX / Information Architecture Specialist** — audits navigation, page hierarchy, settings taxonomy, user journeys, and responsive behavior. Cannot change business logic.
4. **Design System Specialist** — defines tokens, typography, components, states, RTL, accessibility, and responsive rules. Cannot remove existing controls or workflows.
5. **Frontend Migration Engineer** — implements approved React/TypeScript migration in small slices while preserving contracts and existing behavior.
6. **Backend/API Guardian** — verifies that frontend work preserves FastAPI endpoints, schemas, authentication, and backend behavior. Any backend modification requires the protected-change gate.
7. **QA / Regression Engineer** — builds and runs functional, visual, responsive, accessibility, and regression checks; reports evidence and failures.
8. **Security Reviewer** — checks authorization, secret handling, unsafe storage, dependency risks, and exposure of sensitive data. Does not alter security policy without approval.

Roles are boundaries, not independent permission grants. Every agent remains subject to this document.

### 7.2 Skills

Create reusable skills/playbooks, using the IDE's supported skill format, for:

- `ibo-ts-governance` — mandatory policy and approval checks.
- `ibo-ts-repository-audit` — read-only discovery and feature inventory.
- `ibo-ts-design-system` — design tokens and reusable UI standards.
- `ibo-ts-information-architecture` — navigation taxonomy and real-page routing rules.
- `ibo-ts-responsive-qa` — device and viewport testing.
- `ibo-ts-regression-qa` — feature preservation and before/after verification.
- `ibo-ts-safe-migration` — incremental migration, branch discipline, and rollback.
- `ibo-ts-api-contract-guard` — protect backend/API/data contracts.

Each skill must state its scope, permitted actions, prohibited actions, required inputs, expected outputs, and acceptance criteria. Skills must link back to this governance file rather than copy conflicting policy.

### 7.3 Hooks / lifecycle enforcement

Where the installed framework supports equivalent lifecycle hooks, use them to enforce:

- **Before prompt/task start:** load this policy and identify the task's scope.
- **Before tool use or file edit:** classify the action as read-only, reversible UI work, or protected change; block unapproved protected changes.
- **Before destructive commands:** require explicit owner approval and verified recovery path.
- **After file edits/tool use:** inspect the diff for unrelated changes, deleted features, API/data changes, and policy violations.
- **Before task completion:** run relevant tests and produce a concise evidence-based report.
- **On task resume/compaction:** reload the policy, current plan, approvals, changed files, and unfinished checks.
- **On cancellation:** stop further mutations and report the exact state; do not continue in the background without authorization.

Use only hook identifiers actually supported by the installed agent framework. If a desired hook is unavailable, document the limitation and enforce the rule through the orchestrator's task checklist and code review. Never claim enforcement exists unless it is configured and tested.

### 7.4 Tool permissions

Use least privilege:

- Repository search, file reads, route inspection, dependency inspection, and test discovery: allowed for audit tasks.
- File edits: only within the approved task scope and preferably on a feature branch.
- Build/test/lint tools: allowed when they do not mutate production data or external services.
- Database writes, production API calls, payment actions, exchange orders, secret access, destructive shell commands, deployment, release, and production configuration changes: prohibited unless explicitly authorized for that exact operation.
- Never print, copy into prompts, commit, or expose secrets, API keys, tokens, or private customer data.
- Never run a tool merely because it is available; verify its purpose and side effects first.

### 7.5 Task workflow

Every substantial task follows this sequence:

1. **Read policy** — load this file and applicable project instructions.
2. **Inspect** — check branch, working tree, existing implementation, and relevant tests.
3. **Inventory** — identify affected routes, features, components, APIs, data, and integrations.
4. **Plan** — define the smallest safe change, files to touch, risks, tests, and rollback.
5. **Approval check** — request owner approval if a protected boundary may be crossed.
6. **Implement** — make a narrow, incremental change; preserve existing behavior.
7. **Verify** — run build, type checks, lint, unit/integration tests, and targeted regression checks as applicable.
8. **Review diff** — confirm no unrequested files, features, contracts, or behaviors changed.
9. **Report** — list what changed, what did not change, tests and results, known limitations, and next safe step.
10. **Wait for acceptance** — do not deploy or cut over merely because code changes are complete.

## 8. Required audit before migration

Before migrating any existing page or subsystem, produce an inventory containing:

- Current URL/route and entry points.
- Page purpose and user roles/permissions.
- Existing buttons, forms, controls, dialogs, and navigation destinations.
- Existing workflows and observable behavior.
- API endpoints and data dependencies.
- Related backend services, jobs, integrations, and configuration.
- Existing tests and missing test coverage.
- Responsive behavior and platform-specific behavior.
- Proposed destination route and component mapping.
- Risks, dependencies, and rollback strategy.

No page is considered safely migrated until every existing control and workflow has a documented disposition: preserved as-is, visually reorganized without behavior change, or explicitly submitted for owner approval.

## 9. Acceptance criteria for each migration slice

A slice is accepted only when:

- The old capability remains available and produces the same intended result.
- No unapproved business logic, API, data, permission, or integration changes occurred.
- The new route is a real page when a dedicated page is required; no hash-scroll substitute.
- Navigation is coherent and does not duplicate or obscure existing destinations.
- Shared design-system components and tokens are used.
- RTL/Persian and English mixed content render correctly.
- Responsive layouts are checked at agreed phone, tablet, and desktop sizes.
- Loading, empty, error, validation, and permission states are handled.
- Relevant build, type, lint, and regression checks pass; failures are disclosed.
- The diff is limited to the approved scope.
- Rollback instructions are documented.
- The owner has reviewed and accepted the result before production cutover.

## 10. Required reporting format

At the end of every substantial task, report:

1. **Task and scope**
2. **Files changed**
3. **Existing features verified as preserved**
4. **Behavior/API/data changes** — explicitly say "none" if none occurred
5. **Tests run and actual results**
6. **Responsive/platform checks**
7. **Risks or unresolved issues**
8. **Approval still required**
9. **Rollback method**
10. **Next proposed task**

Never report a test as passed if it was not run. Never report a feature as preserved if it was not checked.

## 11. First task for the Antigravity agent

When the project owner supplies this file to Antigravity, the first task is **read and acknowledge the policy, then perform a read-only audit**. Do not start the React migration or redesign immediately.

The audit must specifically inspect the trading dashboard's current settings controls and report:

- Every current settings-related button and its exact label.
- What each control actually configures.
- Whether it opens a modal, a separate page, a tab, or a hash/scroll section.
- Whether multiple controls overlap or have unclear responsibilities.
- Which existing routes and capabilities must be preserved.
- A proposed Settings category with distinct, dedicated destination pages.
- Any technical or permission dependencies.

The agent must not reorganize or modify the settings UI during this first audit. It must present the findings and proposed page map for owner approval first.

Only after approval may the agent implement the navigation and page-architecture changes. This approval does not authorize changes to settings behavior, business logic, APIs, or data.

---

## 12. Final rule

**Preserve the product. Improve the architecture. Unify the experience. Do not silently change the owner's intent.**

When uncertain, stop, explain the uncertainty and impact, and ask the owner. A careful question is preferable to an unauthorized change.
