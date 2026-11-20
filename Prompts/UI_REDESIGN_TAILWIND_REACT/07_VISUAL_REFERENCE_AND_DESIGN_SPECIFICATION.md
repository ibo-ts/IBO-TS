# 07 — IBO-TS Visual Reference and Design Specification

> **Purpose:** Convert owner-selected visual references and the established IBO-TS product requirements into a precise, reviewable design specification.
>
> **Position in V1:** This document supplements Prompts 00–06. It does not replace them, bypass their activation gates, or authorize application implementation by itself.
>
> **Current status:** Specification framework prepared. Visual choices that require the owner's selection remain explicitly unapproved until recorded in the decision register.

## 1. Mission

Create a distinctive, premium, commercially credible visual language for IBO-TS that is grounded in:
1. The actual current product and its verified page/feature inventory.
2. The owner's previously stated product and interface requirements.
3. Visual references explicitly selected or approved by the owner.
4. Platform constraints verified on Android WebView, PWA, and browser.

The goal is not to copy a reference image blindly. Extract its relevant visual principles—such as hierarchy, density, spacing, card composition, chart presentation, navigation, and information grouping—and adapt them to IBO-TS without losing product functionality or identity.

A reference image is inspiration/evidence for a design decision, not proof that its components, behavior, data, or technical implementation are suitable for IBO-TS.

## 2. Authority and non-negotiable protections

Apply Prompt 00 governance and all protections in Prompts 01–06.

- Preserve all existing features, workflows, routes, permissions, data, and business behavior.
- Do not alter backend logic, APIs, authentication, payments, subscriptions, wallets, exchange connections, orders, trading, scanner calculations, signals, risk controls, or Android native behavior as part of visual design.
- Do not remove, hide, simplify away, or replace an existing feature merely to make a screen resemble a reference.
- Do not invent product capabilities, data, metrics, chart values, or user journeys.
- Do not treat this document or a visual reference as approval to edit application code.
- Do not select an unapproved color palette, font, icon family, illustration style, animation, motion effect, UI library, or decorative asset.
- Do not infer approval from silence, a generated proposal, or the presence of a reference image.

When visual quality conflicts with feature parity, accessibility, clarity, or safe operation, preserve the product requirements and report the conflict for owner review.

## 3. Confirmed design direction

The following are established requirements and must be carried into the design proposal:

- Product identity: IBO-TS; design must feel purpose-built for this product, not like an unmodified generic dashboard template.
- Overall character: premium, modern, polished, professional, and commercially credible.
- Default page background: white.
- Language: Persian-first.
- Direction: correct RTL for Persian and correct LTR isolation for English identifiers, values, URLs, and mixed-language content.
- Numerals: English digits throughout the interface, including dates, times, prices, phone numbers, chart labels, TP/SL, and notifications.
- Typography: readable Persian/English pairing, clear hierarchy, suitable sizes, line heights, contrast, and fallback behavior. Final font families and weights require owner approval.
- Layout: responsive across Android WebView, PWA, and browser; Android is the first verification target.
- Navigation: consistent labels, icons, hierarchy, and behavior. Existing independent feature/settings pages and routes must remain independent where the current product uses them.
- Components: coherent visual treatment for headers, navigation, buttons, cards, forms, tables, charts, dialogs, alerts, loading, empty, success, warning, and error states.
- Content: preserve current wording, meaning, labels, and information architecture unless a separate content change is explicitly approved.

These are requirements, not permission to decide every visual detail.

## 4. Visual reference intake and approval

### 4.1 Reference register

For every reference image the owner selects, create a register entry with:

- Reference ID, for example `VIS-REF-001`.
- Exact image or source link, where available.
- Owner's description of what they like about it.
- Relevant screen or component: dashboard, navigation, chart, market list, plan cards, forms, profile, settings, or another verified area.
- Specific visual properties to study: layout, hierarchy, density, spacing, color roles, typography, chart treatment, card shape, borders, shadows, icon treatment, or interaction states.
- Elements explicitly not to copy.
- Decision status: `PROPOSED`, `OWNER_APPROVED`, or `REJECTED`.

Do not mark an image approved merely because it was shown to the owner. Approval applies only to the aspects the owner identifies or confirms.

### 4.2 Multiple references

If references show different styles, do not combine them automatically. Identify overlaps and conflicts, propose a coherent IBO-TS interpretation, and ask the owner to decide where the references disagree.

### 4.3 Missing or unclear references

If the exact reference image is no longer available in the current task record, do not claim to have inspected its details. Ask the owner to resend it or identify it. Continue only with the confirmed requirements in Section 3 until the reference is available.

## 5. Required design inventory before proposing screens

Inspect the current approved baseline and actual application. Build a page-by-page inventory without changing code.

For each page/feature, record:

- Existing route and entry points.
- Purpose and user tasks.
- Current information hierarchy and visible data.
- Existing controls, actions, validation, loading, empty, and error states.
- Existing charts, tables, filters, selectors, and responsive behavior.
- Permissions and role-specific visibility.
- Links to related pages and navigation behavior.
- Platform-specific behavior on Android WebView, PWA, and browser.
- Existing motion/transition behavior, if any, as observed in the current product.

Do not invent missing pages or infer undocumented behavior. Mark unknowns for investigation.

## 6. Required design specification

Prepare a proposed specification before visual implementation. It must include:

### 6.1 Brand and visual language
- Brand expression and visual principles appropriate to IBO-TS.
- Semantic color roles: brand, accent, background, surface, text, border, chart series, and status colors.
- At least two coherent palette proposals only if the available evidence supports meaningful alternatives.
- Contrast checks for text, controls, chart labels, and status indicators.
- Explicit record of the selected palette and owner decision.

### 6.2 Typography and numerals
- Persian and English font candidates, weights, fallbacks, and loading strategy.
- Type scale, line heights, and hierarchy for headings, body text, labels, numeric values, and dense data.
- Mixed RTL/LTR handling and English-digit enforcement.
- Examples for prices, dates, times, symbols, identifiers, and TP/SL.

### 6.3 Layout and component rules
- Page grid, content width, spacing scale, alignment, and responsive rules.
- Header, navigation, cards, forms, buttons, tables, dialogs, alerts, and feedback states.
- Component variants and when each is used.
- Touch target and keyboard interaction requirements.
- Chart and market-data density, labels, legends, tooltips, and overflow behavior.

### 6.4 Page-by-page visual mapping
For every page in the verified inventory, provide:
- Existing purpose and features that must remain.
- Proposed layout and section order.
- Reference IDs and the exact properties being adapted.
- Desktop, tablet, and mobile behavior.
- Android WebView-specific considerations.
- Empty, loading, error, disabled, selected, and permission states.
- Acceptance criteria that can be checked visually and functionally.

Do not provide only a generic dashboard mockup as a substitute for this page-by-page mapping.

### 6.5 Motion and interaction behavior
- First inventory the motion and transitions already present in the product.
- Record their observed purpose and behavior.
- Do not assume the owner requested new animation or motion.
- Do not add, remove, or materially alter motion, transitions, or animation as part of the design proposal unless the exact change is described and separately approved.
- Include reduced-motion and accessibility considerations where applicable.

### 6.6 Assets and dependencies
- List any proposed fonts, icon packs, illustrations, images, UI libraries, or other assets with source, license, size/performance impact, and compatibility notes.
- Do not install or introduce them before the owner approves the exact choices.
- Prefer existing project assets when suitable and verified.

## 7. Design decision register

Maintain a table in the design report with these columns:

| Decision ID | Topic | Proposal | Evidence / reference | Impact | Status |
|---|---|---|---|---|---|
| `DS-001` | Color palette | Pending proposal | Confirmed white-default requirement | All screens | `PROPOSED` |
| `DS-002` | Typography | Pending candidates | Persian-first and English pairing | All screens | `PROPOSED` |
| `DS-003` | Navigation | Pending page inventory | Existing routes and selected references | App shell | `PROPOSED` |
| `DS-004` | Chart presentation | Pending page inventory | Existing chart behavior and selected references | Trading screens | `PROPOSED` |
| `DS-005` | Motion | Inventory existing behavior first | Current product evidence | Relevant components | `NOT_ASSESSED` |

A decision becomes `OWNER_APPROVED` only after the owner explicitly approves that specific proposal. Record rejected and deferred proposals too; do not silently erase them.

## 8. Deliverables

Create the following report after the required inspection and proposal work:

`Prompt/V1/REPORTS/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md`

The report must contain:

1. Status and scope.
2. Source branch and baseline commit.
3. Verified page/feature inventory and any unknowns.
4. Reference register with exact owner-approved aspects.
5. Design principles and proposed visual direction.
6. Color, typography, layout, component, chart, and responsive proposals.
7. Page-by-page visual mapping.
8. Existing motion inventory and any separately proposed changes.
9. Asset/dependency register.
10. Decision register with owner approval status.
11. Accessibility and platform verification plan.
12. Risks, conflicts, and unresolved questions.
13. Evidence links or genuinely captured screenshots, where available.

Do not fabricate screenshots, test results, reference details, approvals, or completion percentages.

## 9. Acceptance criteria and stop point

This specification stage is ready for owner review only when:

- The current page/feature inventory is grounded in the actual approved baseline and repository.
- Every supplied reference has a traceable register entry.
- The proposal covers each relevant page, not just the dashboard.
- Confirmed requirements are separated from proposals and unresolved choices.
- RTL/LTR, English digits, accessibility, responsive behavior, and Android WebView are explicitly addressed.
- Existing features and behaviors are accounted for.
- No unapproved asset, dependency, font, icon, color choice, or motion change has been applied.
- The decision register clearly identifies what the owner must approve.

After presenting the report, stop at `READY_FOR_OWNER_REVIEW`. Do not implement the visual system or begin page migration until the specification has been explicitly reviewed and approved under the existing V1 governance.

## 10. Required owner-facing summary

Explain in clear Persian:

- What was inspected.
- Which visual properties are confirmed requirements.
- Which properties are only proposals.
- Which reference images and aspects were used.
- What remains undecided.
- What will change on each page if the proposal is approved.
- What will not change, especially existing features and business behavior.

Never describe a proposal as the final design before the owner approves it.
