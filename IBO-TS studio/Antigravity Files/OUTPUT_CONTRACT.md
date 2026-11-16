# Antigravity Handoff Output Contract

## 1. Output location

Default generated output directory:

`IBO-TS studio/Antigravity Files/generated/<design-session-id>/`

The Studio may offer another location, but it must be inside the Studio workspace by default. Do not write into the existing IBO-TS application directories.

## 2. Required handoff files

On successful Finish, generate:

1. `00-OWNER-APPROVED-SUMMARY.md`
   - What the owner approved.
   - Selected design direction and rationale.
   - Target platforms and screens.
   - Delegated decisions.
   - Known limitations and assumptions.

2. `01-DESIGN-SYSTEM-TOKENS.json`
   - Color tokens, typography, spacing, sizing, radii, elevation, motion, breakpoints, semantic states.
   - Include units and platform notes.
   - Validate JSON before export.

3. `02-COMPONENT-SPECIFICATIONS.md`
   - Buttons, forms, cards, icons, navigation, dialogs, tables, charts, loading, feedback, and other selected components.
   - Include variants, states, sizing, accessibility, and responsive behavior.

4. `03-PAGE-AND-FLOW-SPECIFICATIONS.md`
   - Page inventory, navigation, user flows, dialogs, responsive layouts, and cross-platform differences.
   - Do not invent or change business logic.

5. `04-MOTION-AND-INTERACTION-RULES.md`
   - Scroll behavior, transitions, micro-interactions, reduced-motion behavior, performance constraints.

6. `05-PLATFORM-IMPLEMENTATION-GUIDANCE.md`
   - Web/PWA, current Android WebView, and any separately approved React Native target.
   - Shared tokens versus platform-specific components.
   - Do not assume migration to React Native has been approved.

7. `06-ANTIGRAVITY-RULES.md`
   - Proposed project rules and guardrails.
   - Preserve current features and prohibit unauthorized business/backend changes.

8. `07-ANTIGRAVITY-TASKS.md`
   - Small ordered tasks with dependencies, acceptance criteria, test plan, rollback notes, and approval gates.

9. `08-AGENT-AND-HOOK-PROPOSALS.md`
   - Suggested agent roles, skills, tasks, hooks, and event triggers.
   - Mark every item as a proposal requiring Antigravity review and owner approval.
   - Never claim that a hook or agent is installed or active merely because a file was exported.

10. `09-VALIDATION-AND-OPEN-ITEMS.md`
    - Contradictions checked, unresolved questions, performance/accessibility checks, integration status, and test evidence.

11. `manifest.json`
    - Session ID, schema version, timestamp, selected direction, file list, validation status, and hashes if implemented.
    - Must not contain credentials or personal secrets.

## 3. Output quality

- Write clear, actionable instructions, not vague slogans.
- Use Persian for owner-facing explanations and English for stable technical identifiers where appropriate.
- Every task must include scope, files/surfaces affected, prohibited scope, dependencies, acceptance criteria, tests, and rollback.
- Clearly distinguish facts from assumptions and recommendations.
- Include source links for any external technical claims verified during implementation.
- Do not include secrets or private production data.

## 4. Export validation

Before writing:
- Validate JSON syntax.
- Check required files exist.
- Check internal links and referenced paths.
- Scan for API keys, tokens, passwords, private keys, and secret-like values.
- Verify no output path escapes the Studio directory.
- Verify no instruction silently authorizes production changes.
- Show the owner the exact file list and summary.

## 5. Git behavior

After the owner presses Finish, the Studio should commit the approved handoff package to GitHub if GitHub integration is connected. Before Finish, show the exact file list, repository, target branch, and diff so the owner knows precisely what will be committed. Use a dedicated Studio handoff branch by default; allow a different target branch only when the owner explicitly selects it. The Finish action is the owner's explicit approval for this exact handoff commit. Never commit secrets or modify files outside the Studio directory. If GitHub is not connected, explain that a GitHub connection/token with the minimum required repository permissions is needed for the commit, and offer a local-only export instead. Never claim a commit succeeded until GitHub confirms it.

The current specification files in this repository are documentation only. They do not create a working EXE or activate Antigravity agents, hooks, or tasks.
## 6. Live-preview evidence and local cleanup

The handoff may include optional owner-approved preview evidence:
- Short preview videos or screenshots for selected motion and responsive behaviors, stored under the design-session output folder only if the owner opts in.
- A preview index describing what each recording demonstrates, its viewport, and the related component/design decision.
- Do not include browser profiles, cookies, credentials, local session tokens, or unrelated screen recordings.

Before Finish completes:
- Save the approved draft and generate the reviewed handoff.
- Close all temporary preview pages and browser contexts.
- Stop the local preview service and other Studio-owned workers.
- Release the dynamically selected local port.
- Verify the service is no longer listening and show the cleanup result.
- If cleanup fails, report the failure and keep Finish from falsely claiming a clean shutdown; provide a safe retry/recovery path.
