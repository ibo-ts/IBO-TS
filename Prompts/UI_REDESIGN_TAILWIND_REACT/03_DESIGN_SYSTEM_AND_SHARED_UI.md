# 03 — IBO-TS Design System and Shared UI Implementation

> **ACTIVATION GATE**
>
> Execute only after Prompt 00 and Prompt 01 are completed and explicitly approved, and Prompt 02 Stage A and Stage B have produced an owner-approved design specification. Verify the approval and the exact approved specification before proceeding.
>
> If the approved design specification is absent, incomplete, or ambiguous, stop. Do not choose visual values on the owner's behalf.
>
> This prompt authorizes only the shared design-system unit(s) explicitly approved by the owner. It does not authorize migrating all product pages.

## 1. Goal

Translate the approved IBO-TS design specification into a reusable, accessible, responsive design system and shared UI foundation for the React + TypeScript frontend.

The system must support a consistent product experience across Android WebView, PWA, and browser, with Android first in verification order.

## 2. Inputs to verify

Read:
- Prompt 00 governance.
- Prompt 01 approved baseline report.
- Prompt 02 approved architecture and design specification.
- The exact owner-approved unit ID(s) for this execution.
- Current source and current branch/commit.

Do not rely on old screenshots or memory as proof of the current implementation. Compare against the actual approved specification and current code.

## 3. Design tokens

Implement only approved values and document their semantic purpose:
- Brand and neutral color roles, surfaces, borders, text, states, and chart colors.
- Typography families, weights, scale, line heights, and Persian/English fallback behavior.
- Spacing, sizing, radii, shadows, elevation, and layout constraints.
- Breakpoints and responsive behavior.
- Focus, hover, pressed, selected, disabled, loading, success, warning, and error states.
- Motion rules and reduced-motion behavior, only if motion was approved.

Do not hardcode inconsistent values across components when an approved token exists. Do not invent a dark theme or dark-mode behavior if it is not in the approved scope. Ensure the approved white-default design remains the default.

## 4. Shared components

Build only components identified in the approved unit scope, which may include:
- App shell and page container.
- Header, navigation, menus, breadcrumbs, and page title region.
- Buttons, icon buttons, links, badges, cards, dividers, and tooltips.
- Form controls, labels, validation messages, password/API-secret visibility controls where already required.
- Tables, empty states, loading indicators, alerts, dialogs, and confirmation patterns.
- Responsive layout primitives.

For each component, define:
- Purpose and variants.
- Props and TypeScript types.
- Keyboard and touch behavior.
- RTL/LTR behavior.
- Responsive behavior.
- Accessibility semantics.
- Visual states and test cases.

Do not replace existing feature-specific behavior with generic components. Shared UI must be a presentation layer, not a new source of business logic.

## 5. RTL, LTR, and numerals

- Use correct document and component direction.
- Isolate English identifiers, symbols, URLs, API values, and mixed-direction strings to avoid reordering.
- Use English digits consistently for all UI numbers.
- Test Persian punctuation, dates, currency, chart axes, TP/SL, phone numbers, and mixed Persian/English labels.
- Avoid fragile manual spacing or directional Unicode hacks unless a documented compatibility requirement demands them.

## 6. Responsive and platform behavior

Verify actual Android WebView first, then PWA, then browser:
- Touch target sizes and spacing.
- Navigation and back behavior.
- On-screen keyboard and input focus.
- Safe areas and viewport sizing.
- Scrolling, sticky elements, dialogs, and overlays.
- Small-screen text wrapping and chart/table overflow.
- PWA install and display-mode behavior where relevant.

Do not claim platform support based only on desktop responsive emulation.

## 7. Quality gates

Before requesting review:
- Run type checking, linting, build, and component tests where configured and safe.
- Add focused tests for component variants, directionality, keyboard operation, and responsive states.
- Compare captured screens against the approved design specification.
- Review contrast and readable text sizing.
- Confirm no protected business logic, API contract, or unrelated page was changed.
- Review the complete diff and verify rollback.

## 8. Deliverables and stop

Create or update only approved design-system files and tests. Maintain an append-only report at:
`Prompt/V1/REPORTS/03_DESIGN_SYSTEM_SHARED_UI.md`

Report approved design decisions, implemented tokens/components, changed paths, tests, platform checks, deviations, open questions, commit, and rollback. Stop at `READY_FOR_OWNER_REVIEW`. Do not migrate additional pages until the owner explicitly approves the completed shared UI unit.
