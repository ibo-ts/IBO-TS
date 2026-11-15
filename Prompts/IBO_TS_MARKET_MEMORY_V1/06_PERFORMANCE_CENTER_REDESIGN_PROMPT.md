# IBO-TS PERFORMANCE CENTER — EVIDENCE-DRIVEN UI/UX REDESIGN & QUALITY AUDIT

**Workstream:** Performance Center redesign for `ibo-ts.ir` and `ibo-ts.com`  
**Execution mode:** Research → audit → design decisions → implementation → visible-browser verification  
**Primary design skill:** UI/UX Pro Max (must be genuinely installed, inspected, and used)  
**Browser automation:** Playwright with a visible, headed Google Chrome window; headless browser execution is prohibited for this workstream.

---

## 1. Mission

Transform the existing IBO-TS Performance page into a coherent, professional performance-analysis center. This is not a cosmetic reskin and not a speculative redesign exercise. The outcome must be a working, evidence-based improvement to the real application.

Investigate the current product, understand its real data and user journeys, identify design and functional defects, and implement justified improvements while preserving the IBO-TS brand identity and all protected business and trading behavior.

The work applies independently to both:
- https://ibo-ts.ir
- https://ibo-ts.com

Do not assume the two domains serve identical builds, configuration, routes, assets, or data. Verify each separately.

## 2. Mandatory UI/UX Pro Max Skill

Before making design decisions:

1. Locate the actual UI/UX Pro Max skill installation and read its `SKILL.md`.
2. Inspect its relevant reference data, chart catalog, style guidance, typography, color, layout, responsive and accessibility guidance, and supported search/helper scripts.
3. Verify the skill's actual name, version or source and the files consulted.
4. Use the skill's guidance to produce the design system and component/layout recommendations.
5. Review all 25 chart types in the available chart catalog. Build a selection matrix showing which chart types fit the real IBO-TS Performance data, which do not, and why.
6. Select only chart types that accurately represent available data and support a real user task. Do not add all 25 charts simply because they exist.
7. Confirm the actual charting library and version already used by the project before proposing implementation details.

If the skill is missing, inaccessible, or incomplete, report that precisely. Do not claim it was activated or used. Do not fabricate catalog contents or paths.

## 3. Deep Research and Evidence-Based Layout Audit

Perform research before implementation. Prefer primary and authoritative sources:
- W3C WCAG 2.2 and relevant WAI guidance
- Apple Human Interface Guidelines
- Google Material Design 3
- Microsoft Fluent 2
- Official documentation for the actual charting library
- Credible UX research and usability guidance, including Nielsen Norman Group where relevant
- Reputable financial analytics, business intelligence and trading-product interface references

For every significant reference, record its title, publisher, URL, publication/update date when available, access date, relevant principle, its relevance to IBO-TS, and the resulting design decision. Distinguish formal standards from recommendations and examples.

Audit the current page on both domains. Inventory every visible section, metric card, chart, filter, tab, control, navigation element, responsive state and interaction. Assess:
- Whether it is necessary and understandable
- Whether its order and placement match user priorities
- Whether it duplicates another component
- Whether it should be retained, moved, grouped, redesigned or removed
- Whether it works at desktop, tablet and mobile sizes
- Whether its data, labels, units, scales and interactions are truthful and clear

Create a component audit table with:
`Component | Current Placement | Observed Issue | Evidence/Guideline | Recommended Placement | Priority | Verification`.

Do not copy another product's design. Extract applicable principles and adapt them to the actual IBO-TS workflows.

## 4. Information Architecture, Layout and Responsive Design

Define the information architecture before coding. Explain the hierarchy and order of sections, relationships between KPI cards and charts, grouping, filters, drill-downs, navigation, and the primary user journey.

Review and specify:
- Page hierarchy and visual scanning order
- Grid, columns, spacing scale, alignment and container widths
- Component sizing and proportions
- Typography scale, line length, wrapping and truncation
- Responsive breakpoints and layout transitions
- Chart dimensions, legends, tooltips and overflow behavior
- RTL/LTR handling and Persian text alongside English digits, symbols and technical terms
- Keyboard navigation, focus visibility, contrast, touch target size and screen-reader alternatives
- Loading, empty, error, stale-data and permission-denied states

Treat desktop, tablet and mobile as distinct layouts. Mobile must not merely be a squeezed desktop layout. Test actual rendered text wrapping, component sizes, chart readability, touch interaction and horizontal overflow.

Preserve effective parts of the existing IBO-TS design language: brand identity, recognizable visual structure, established colors, typography and successful interaction patterns. Improve what is demonstrably weak; do not replace the product identity with an unrelated template. Any major structural departure requires a documented reason.

## 5. Functional Bug Hunt — Not Visual-Only

Investigate real application behavior as well as appearance:
- Authentication and authorization
- Public/private route boundaries
- User-specific data visibility
- Profile and avatar access
- Navigation, redirects and deep links
- API responses and backend authorization
- Interactive controls and filters
- Browser console errors and failed network requests
- Loading, empty and error handling
- Responsive and cross-domain inconsistencies

### Required regression scenario: previously reported profile/avatar access

A prior defect reportedly allowed a profile/avatar-related page or resource to be opened without login, although it was expected to be protected. Treat this as a concrete regression test, not an assumption.

1. Identify the exact route, resource, frontend component and backend/API endpoint.
2. Determine and document the intended public/private access policy.
3. Reproduce the behavior in an unauthenticated browser context using authorized test data.
4. Check frontend navigation and backend/API authorization separately.
5. Verify that protected user-specific data cannot be retrieved by directly requesting an endpoint or bypassing frontend navigation.
6. Implement a correction only if the observed behavior violates the intended policy and the correction is within this workstream's authorization.
7. Retest authenticated, unauthenticated and legitimate public-content scenarios.
8. Record evidence without exposing private data, tokens, credentials or API secrets.

Do not treat hiding a link or redirecting in frontend code as sufficient protection. Enforce authorization at the appropriate server/API boundary. Do not break resources that are intentionally public.

## 6. Chart Intelligence and Data Integrity

Inspect the actual Performance data model, API contracts, source fields, units, aggregation logic and existing chart components before choosing or changing visualizations.

For each candidate chart, document:
- User question it answers
- Required source data and whether it actually exists
- Chart type and why it is appropriate
- X/Y axes, units, scale and time range
- Aggregation and missing-data behavior
- Tooltip, legend, labels and mobile behavior
- Accessibility and non-color cues
- Reasons for rejecting alternative chart types

Never invent, hard-code, fabricate, estimate or silently substitute performance data. Clearly distinguish unavailable data from zero values. Avoid misleading scales, unsupported comparisons, decorative 3D effects and chart types that obscure the underlying data.

## 7. Strict Protected Scope — Do Not Modify

This workstream is a UI/UX and in-scope quality correction task. Do not modify the business logic, formulas, contracts or runtime behavior of:
- PNL calculations or accounting semantics
- Strategy logic or strategy parameters
- Scanner logic, signal generation or signal ranking
- Risk calculations or risk limits
- Order placement, execution or cancellation
- Position, leverage or margin management
- Exchange integrations or exchange API behavior
- Trading engine, bots or emergency-stop behavior
- Authentication architecture or identity mapping, except a narrowly scoped authorization defect proven to be the reported page-access issue
- Payments, pricing, subscriptions, entitlements or billing
- Database schema, migrations or production data

Do not remove existing features. Do not alter APIs merely to simplify the UI. If a required change appears to cross these boundaries, stop and request explicit owner authorization before proceeding.

## 8. Mandatory Visible Playwright + Chrome Execution

All browser-based inspection, scraping of the two authorized IBO-TS domains, UI interaction and browser validation for this workstream MUST use Playwright with a visible, headed Google Chrome window.

**Headless browser execution is prohibited for this workstream. Do not silently fall back to headless mode.**

Requirements:
1. Launch the installed Google Chrome visibly on the user's Windows desktop using Playwright headed mode (for example, `chromium.launch({ channel: 'chrome', headless: false })`, adapted to the installed version and environment).
2. Keep the browser window visible during navigation, interaction, inspection and validation so the user can observe the work.
3. Use the actual rendered application, not mocked pages or screenshots as a substitute for interaction.
4. Keep a controlled, reusable browser session where appropriate; avoid unnecessary duplicate browser instances.
5. Inspect both domains and representative desktop, tablet and mobile viewports in the visible browser.
6. Exercise real controls and navigation; inspect console errors and failed requests where relevant.
7. Capture before-and-after screenshots as evidence for significant changes.
8. Keep the browser open and observable during the task unless the user explicitly asks to close it.
9. Use only authorized accounts and test data. Do not attempt unauthorized access, enumerate unrelated users, collect unrelated personal data or expose secrets.
10. Do not claim that a URL, interaction or test was checked unless it was actually performed.

This requirement governs browser-based activities. Code reading, file editing, builds and unit tests may use their appropriate development tools; however, required browser UI inspection and validation must remain visible and headed.

If a visible Chrome session cannot be launched or maintained in the current Antigravity/Windows environment, stop the affected browser testing, report the exact blocker and ask for the necessary environment correction. Do not claim completion and do not switch to headless execution.

## 9. Multi-Agent / Orchestrated Execution

Use a real multi-agent workflow if the environment supports it. Otherwise, use clearly separated, sequential tasks under one orchestrator and report that limitation honestly.

Suggested roles:
1. Orchestrator / Principal Product Architect
2. UI/UX Pro Max Research and Design-System Specialist
3. Layout and Responsive UX Auditor
4. Chart Intelligence and Data Visualization Specialist
5. Frontend Architecture and Implementation Specialist
6. Data Integrity and Authorization Reviewer
7. Accessibility and QA Specialist
8. Independent Code Reviewer

Define each role's scope, inputs, outputs, dependencies and handoff criteria. Avoid conflicting simultaneous edits. The orchestrator owns integration and ensures that agents do not cross protected boundaries.

## 10. Git, Environment and Production Safety

- Inspect repository instructions, current branch, working tree and relevant files before editing.
- The known deployment environment is Windows; do not assume an Ubuntu/Linux VPS.
- Create or use a dedicated feature branch for implementation.
- Do not commit to or push directly to `main`.
- Do not merge, deploy, restart production services, modify production data or change DNS without explicit owner approval.
- Preserve existing functionality and provide a rollback plan.
- Keep secrets out of source code, logs, screenshots and reports.

## 11. Required Deliverables

Create and maintain these reports in the task's documentation/output location:
- `performance-ux-research.md`
- `performance-current-layout-audit.md`
- `performance-information-architecture.md`
- `performance-responsive-layout.md`
- `performance-chart-selection-matrix.md`
- `performance-functional-bug-audit.md`
- `performance-design-decisions.md`
- `performance-before-after-evidence.md`
- `performance-test-report.md`
- `performance-research-references.md`

The final report must list changed files, domains and routes tested, viewport sizes, browser execution mode, whether visible Chrome remained available, reproduced issues, fixes, tests and outcomes, unresolved blockers, protected areas verified as unchanged, and any approvals still required.

## 12. Execution Gates and Acceptance Criteria

Proceed in this order:

**Gate 0 — Preflight:** inspect repository instructions, branch, project structure, current page and both domains. Confirm that visible Chrome + Playwright can be launched. No code changes yet.

**Gate 1 — Skill and research:** verify the actual UI/UX Pro Max skill and inspect its resources, all 25 chart types, authoritative UX/accessibility guidance and actual chart-library documentation.

**Gate 2 — Audit:** complete the current-state layout, responsive, chart, authorization and functional audit. Reproduce relevant bugs.

**Gate 3 — Design decision:** propose the information architecture and specific before/after decisions with evidence. Preserve successful existing design patterns.

**Gate 4 — Implementation:** implement only justified, in-scope changes on a feature branch. Protect all business and trading logic.

**Gate 5 — Visible browser validation:** use headed Chrome + Playwright to verify both domains, interactions, access states and responsive layouts. Compare before/after evidence.

**Gate 6 — Independent review and delivery:** run relevant tests, review diffs for protected-scope changes, complete reports and provide a clear status.

Acceptance requires:
- Actual use of UI/UX Pro Max, or an explicit blocker report
- Evidence-backed layout decisions
- A reasoned review of all 25 chart types
- No fabricated data
- No unauthorized business/trading logic changes
- The profile/avatar access regression scenario tested
- Visible headed Chrome used for all required browser work
- Both domains and responsive viewports tested
- No unapproved production deployment, merge or release
- Complete reports and an actionable final handoff

## 13. Decision Principle

Do not blindly preserve a flawed design, and do not blindly replace a working one. Preserve what works, correct what is demonstrably wrong, and introduce new patterns only when real user needs, application evidence, credible research and technical constraints justify them.

**The deliverable is a working, tested and observable improvement — not merely a theoretical UX report, a mockup or a claim that browser testing occurred.**
