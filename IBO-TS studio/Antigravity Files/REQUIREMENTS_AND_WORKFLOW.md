# Requirements and Guided Workflow

## 1. Product definition

IBO-TS Studio is a standalone Windows desktop design decision tool. It is separate from the IBO-TS trading platform. The user interacts with a Persian, right-to-left WebView interface hosted locally. The deliverable is a Windows executable and, after the design interview, an Antigravity handoff package.

## 2. The central workflow rule

**Component-first, full-template-second.** The owner first experiments with individual visual and behavioral elements. The Studio then uses the approved component decisions to generate multiple complete, coherent design directions. Never show complete template choices as the first design-selection step.

All selections remain draft decisions until the final review and Finish confirmation.

## 3. Stage A — Setup and prerequisites

Before design questions:
- Explain what the Studio needs to run on Windows.
- Check WebView2 Runtime, desktop shell prerequisites, write permissions, disk space, and local port availability.
- Ask whether AI generation should use a cloud API, a connected provider, or demo mode.
- Ask whether Figma integration is wanted. It is optional.
- Explain any required accounts, API keys, permissions, network access, and possible costs.
- Distinguish mandatory requirements from optional enhancements.
- Test enabled integrations before proceeding.
- Offer a skip/demo path when feasible.

## 4. Stage B — Project context and design constraints

Collect or confirm:
- Target surfaces: public website, logged-in web app, PWA, Android app (current WebView and/or proposed React Native direction), admin/CMS, and shared dialogs/overlays.
- Existing IBO-TS brand assets and approved colors, fonts, logos, and wording.
- Persian RTL and English LTR requirements.
- Light/dark theme needs.
- Target screen sizes and supported Windows/Android devices.
- Accessibility expectations, reduced-motion support, readable contrast, keyboard navigation, touch target sizes.
- Performance expectations for low-end phones and slower networks.
- Existing screens/features that must be preserved.
- Explicitly forbidden changes to business logic, APIs, database, authentication, subscriptions, payments, exchange connections, scanner, and trading behavior.

Use existing project context only after a read-only audit. Do not infer that a feature can be removed or redesigned functionally.

## 5. Stage C — Component experiments

For each relevant component family, generate original options and let the owner compare them. The default counts are configurable, not fixed. Suggested counts: 8–30 for simple components and 3–10 for complex patterns. Avoid overwhelming the owner; show a manageable batch and allow “more options”.

Families include:
1. Typography: Persian and Latin font pairings, weights, sizes, line heights, number styles, headings, body text, labels.
2. Color system: brand, neutral, semantic colors, charts, surfaces, borders, states, contrast.
3. Buttons: primary, secondary, tertiary, destructive, icon-only, loading, disabled, hover, pressed, focus.
4. Icons: style, stroke weight, filled/outline, consistency, RTL directionality.
5. Cards: market data, signal, subscription, profile, metric, performance, summary.
6. Forms: text, password/API secret, validation, helper text, eye toggle, error and success states.
7. Navigation: desktop navbar, mobile bottom navigation, side menu, tabs, breadcrumbs.
8. Dialogs and overlays: login popup, confirmation, alert, drawer, tooltip, popover, toast.
9. Data display: tables, charts, badges, filters, pagination, empty states.
10. Loading and feedback: skeleton, progress, spinner, retry, offline, error, success.
11. Motion and interaction: scroll behavior, reveal-on-scroll, parallax only if justified, page transitions, hover/tap feedback, modal transitions, chart motion, loading motion, micro-interactions.
12. Responsive behavior: desktop, tablet, mobile, portrait/landscape, touch vs pointer.
13. Theme behavior: light/dark and system preference.
14. Accessibility: contrast, focus visibility, keyboard support, screen-reader labels, reduced motion.
15. Special patterns discovered during audit.

For each family:
- Explain the decision in everyday Persian.
- Show original visual alternatives with labels and meaningful differences.
- When motion is relevant, show a real short animation or interactive prototype; a still image alone is insufficient to demonstrate movement.
- Show examples in the context of IBO-TS, not unrelated generic screens.
- Ask whether to choose one, choose several, request more, or delegate to “به صلاح خودت پیش برو”.
- Record the choice, reason, version, and affected components.
- Preserve the ability to go back and revise.

Do not use third-party images or stock templates as the generated design options. Use original generated previews. If an external visual reference is shown for explanation, label it clearly as a reference, not as an original proposal.

## 6. Motion and modern design capabilities

The Studio must proactively ask about relevant current design behaviors, not only static appearance. Examples include:
- Normal versus smooth scrolling.
- Sticky headers and sticky panels.
- Scroll-triggered reveals and section transitions.
- Hover, pressed, focus, and disabled feedback.
- Modal, drawer, menu, and page transitions.
- Loading skeletons and progress indicators.
- Animated chart updates and data refresh cues.
- Toasts and notifications.
- Reduced-motion preference and disabling nonessential movement.

Do not blindly include every fashionable effect. Explain the benefit, trade-off, performance impact, accessibility impact, battery/network impact, and whether it is appropriate for a trading dashboard. The user should be able to choose or delegate. Avoid motion that distracts from prices, risk, orders, or time-sensitive data.

## 7. Stage D — Cross-platform behavior

For every selected component, define how it behaves on:
- Desktop web.
- Mobile web/PWA.
- Android WebView app.
- Potential React Native app, if separately approved.
- Admin/CMS screens.

Shared visual identity does not mean identical layout. Adapt density, navigation, touch behavior, and screen composition to each platform while keeping the same design tokens and component intent. Clearly identify components that cannot be shared directly and require platform-specific implementation.

## 8. Stage E — Generate complete design directions

Only after component experiments have been reviewed:
- Compose 4, 10, or 15 complete design directions, as selected by the owner.
- Each direction must be internally consistent and use the selected design tokens and component choices.
- Each direction should include representative screens for every relevant surface: public site, dashboard, login/register, plans/subscriptions, key feature pages, dialogs, navigation, admin/CMS, and mobile layouts.
- Show a coherent multi-screen preview and explain its visual character.
- Clearly identify any intentional variations and trade-offs.
- Do not mix incompatible component families.
- Offer “generate more”, “revise this direction”, and “use best judgment”.
- Allow a documented hybrid assembled from compatible parts, with conflict checking.

## 9. Stage F — Compare and revise

Provide side-by-side comparisons and a checklist covering:
- Brand fit.
- Readability and Persian typography.
- Visual consistency.
- Responsive behavior.
- Accessibility.
- Motion/performance balance.
- Trading-data clarity.
- Implementation complexity.
- Maintainability.
- Compatibility with existing app constraints.

When a foundational choice changes, identify dependent previews and regenerate only the affected pieces where practical.

## 10. Stage G — Open-ended owner prompt

Before final review, display a prompt box:

“چیزی هست که من نپرسیده باشم و باید در طراحی رعایت کنم؟ هر چیزی به ذهنت می‌رسه بنویس.”

For each answer:
1. Parse the requirement.
2. Summarize the understood meaning in plain Persian.
3. Identify affected screens, components, platforms, and constraints.
4. Check for conflict with prior decisions and project protections.
5. If ambiguous, ask one focused question at a time.
6. If clear, show how it will be included and ask for confirmation.
7. Do not finish the workflow while material ambiguity remains.

## 11. Stage H — Final review

Show:
- All approved and delegated decisions.
- All assumptions.
- All unresolved items.
- Integration status.
- Known limitations.
- Platform coverage.
- Performance/accessibility checks.
- Exact handoff files to be generated.

Selections are drafts until the owner confirms the final review. Back navigation and editing must remain available.

## 12. Finish gate

Enable Finish only after the owner explicitly confirms the final review and the required checks pass. Finish exports the handoff only. It does not change the IBO-TS application, activate hooks, or start autonomous agents.

If an optional integration is not connected, clearly mark any affected export as unavailable or based on a documented fallback. Never silently pretend an integration was tested.
## 13. Temporary local session and cleanup

- Run the Studio interface and preview services only on the local Windows computer.
- Bind local services to 127.0.0.1 only and choose an unused port dynamically for each run.
- Do not expose the port to other devices, the LAN, or the internet.
- When Finish is completed, the Studio is closed, or the owner cancels the session, stop the local service and all preview workers, close browser contexts/pages, and release the port.
- Verify and display the shutdown result. Never report cleanup success based only on a shutdown request.
- Save the user's draft before stopping services. A later launch restores the draft and creates a new temporary local session.
- No local server should remain running in the background after the Studio exits.

## 14. Live preview, browser interaction, and video

The owner must be able to inspect the work visually while it is being generated:

- Display generated buttons, icons, cards, forms, menus, popups, pages, and full design directions in an interactive preview inside the same WebView window.
- Support real interaction: click/tap, scroll, resize between desktop/tablet/mobile sizes, open/close dialogs, and inspect transitions.
- For motion-heavy choices, provide playable animation demonstrations and optional short video recordings; do not rely on static screenshots.
- Evaluate a browser automation tool such as Playwright for isolated preview navigation, repeatable interactions, screenshot/video recording, and responsive checks. Select it only after verifying official documentation, current Windows compatibility, packaging requirements, and licensing.
- Preview content must be generated in a separate temporary workspace and must not modify the actual IBO-TS application.
- The owner can close a preview and move to another option; temporary pages/contexts should close automatically. Keep recordings only in the local draft workspace until the owner chooses to export them.
- Show a clear loading/error state if preview generation fails; never pretend a preview or recording exists when it does not.

## 15. Full decision coverage

The guided interview must cover both visual choices and behavior, and should discover additional needs rather than assuming the examples below are exhaustive:

- Typography, Persian/Latin font pairing, font licensing and distribution rights.
- Color palette, semantic colors, light/dark themes, contrast, borders, shadows, radii, spacing, density.
- Every button type and state; icon families and direction; cards; forms; password/API-secret visibility; validation; menus; navigation; tabs; tables; charts; filters; badges; tooltips; popovers; dialogs; login/register flows; notifications; loading, empty, offline, error, and success states.
- Scroll mode, sticky elements, scroll-triggered effects, page transitions, hover/tap/focus/pressed feedback, micro-interactions, chart animation, skeletons, and reduced-motion settings.
- Responsive behavior across desktop, tablet, and mobile; portrait/landscape; touch versus pointer.
- Accessibility, keyboard operation, readable text, screen-reader labels, focus states, and reduced-motion preference.
- Performance on low-end Android phones, slower networks, memory/battery use, and data-heavy trading screens.
- Platform-specific behavior for website, PWA, current Android WebView, proposed React Native app only if separately approved, and CMS/admin.
- For each topic, explain in plain Persian, show a relevant visual example, state trade-offs, and allow choose, multi-select, more options, or “به صلاح خودت پیش برو”.
- Do not force irrelevant fashionable effects into every page. Explain when an effect is unsuitable, especially around trading prices, risk, orders, and urgent actions.
