# PHASE 2 — UI/UX, DESIGN SYSTEM, AND RESPONSIVE QUALITY

## Objective

Improve visual consistency and usability across IBO-TS without changing business logic or protected trading behavior.

## Required audit and design

- Reuse the project's current framework, CSS architecture, components, and installed dependencies where suitable.
- Define or consolidate design tokens for typography, spacing, color, borders, elevation, focus, and motion.
- Standardize buttons, inputs, selects, tables, cards, dialogs, alerts, navigation, empty states, loading states, and error states.
- Remove arbitrary decorative geometry and inconsistent one-off styling.
- Keep the interface polished, restrained, modern, and consistent with IBO-TS branding.
- Ensure contrast, keyboard focus, accessible labels, touch targets, and reduced-motion support.
- Verify desktop, mobile, PWA, and Android WebView layouts.
- Preserve Persian RTL and ensure future English LTR support.
- Keep charts and trading information presentation-only; do not change their data, calculations, signal logic, or trading actions.

## Change safety

Before changing a shared component or stylesheet, list every page that consumes it. Test all affected pages and both themes where supported. Avoid global selectors that can leak into unrelated screens. Do not replace a working component library without evidence and owner approval.

## Acceptance

A page/component matrix, before/after evidence, responsive checks, accessibility checks, and regression results are recorded. No business rules or protected trading behavior changed.
