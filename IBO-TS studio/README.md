# IBO-TS Studio

A standalone Windows desktop design-planning studio for IBO-TS. This folder is intentionally isolated from the existing trading platform.

## Purpose

Create a local Windows `.exe` application whose interface is hosted in an embedded WebView and served from a local-only development server. The app guides the owner through a staged, visual design discovery process:

1. Collect project constraints and confirm prerequisites.
2. Generate original UI component alternatives (not copied templates).
3. Let the owner select or delegate each decision.
4. Keep all selections as a draft.
5. Generate several coherent, complete multi-platform design directions from the selected components.
6. Review, compare, revise, and only then produce a final handoff package for Antigravity.
7. Export Antigravity-ready prompts, rules, tasks, agent definitions, and hook proposals into a clearly named output folder.

## Important boundaries

- This is a planning and design tool, not the IBO-TS production application.
- Do not edit, move, delete, refactor, or run migrations against existing IBO-TS application files.
- Do not connect to production services or trading/exchange APIs.
- Do not commit API keys, access tokens, passwords, private keys, or other secrets.
- Do not automatically apply generated design changes to the main application.
- The Finish action only finalizes a reviewed handoff package. The owner separately instructs Antigravity when to inspect and implement it.
- All generated output must be reviewable, versioned, and reproducible.

## Suggested implementation direction

Use a Windows desktop shell such as .NET (WPF or WinUI) with WebView2, or another well-supported Windows wrapper after a short technical feasibility check. The UI may be built with React and TypeScript. This is a proposed direction, not a locked technology decision. Keep the local server bound to loopback only.

Do not assume Figma is required. The core studio should work without a Figma account or Figma API key. Treat Figma import/export as an optional integration and request credentials only if the owner enables that feature. Likewise, ask for an AI provider/API only if online generation is selected; provide a clear provider comparison and a no-secret demo mode.

## Documentation

- `Antigravity Files/IBO-TS_STUDIO_MASTER_PROMPT.md`: primary build instruction for Antigravity.
- `Antigravity Files/REQUIREMENTS_AND_WORKFLOW.md`: detailed product behavior and staged questionnaire.
- `Antigravity Files/INTEGRATIONS_AND_SECURITY.md`: prerequisites, credentials, secret handling, and security rules.
- `Antigravity Files/OUTPUT_CONTRACT.md`: exact handoff files and Finish behavior.

## Status

Specification only. No executable, app code, production changes, or external integrations are created by these documents.
## Local-only preview and process lifecycle

The Studio must run its UI and all temporary previews on the owner's Windows computer only. Any local HTTP service must bind to loopback (127.0.0.1), use a dynamically selected free port, and never listen on the LAN or public internet. The desktop host owns the child process and must stop it on Finish, normal close, or controlled shutdown; release the port and close preview/browser sessions. Do not leave a background server running. Save draft choices locally before shutdown so the owner can resume later.

The owner must be able to watch live, interactive previews inside the Studio WebView, including motion and transitions. Provide an embedded preview/recording flow (for example, controlled browser automation and video capture after verifying the suitable maintained tools). It must show the actual generated page running in an isolated preview, not just a static mockup. Preview sessions must be temporary and isolated from the IBO-TS production app.
