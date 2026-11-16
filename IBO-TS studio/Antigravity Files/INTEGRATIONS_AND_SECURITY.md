# Integrations, Prerequisites, and Security

## 1. Principle

Ask for access only when a feature genuinely needs it. Do not assume that Figma, a paid AI provider, GitHub write access, or any other external service is mandatory for the Studio's core workflow.

## 2. Windows prerequisites

The setup wizard must inspect and explain:
- Windows edition/version and CPU architecture.
- WebView2 Runtime availability and version.
- Required .NET Desktop Runtime or other selected desktop runtime.
- Disk space and write permissions.
- Local port availability.
- Network access only for features that need it.

Use official Microsoft documentation/download pages for WebView2 and the selected runtime. Verify current links and requirements at implementation time. Do not tell the owner to install Linux, Ubuntu, Termux, or Docker unless a separately approved optional development task truly requires it.

## 3. AI provider

The Studio may need an AI provider to generate original design concepts and interpret free-text requirements. This is a conditional dependency, not an automatic assumption.

Before requesting an API key:
- Explain which provider is proposed and why.
- Verify official documentation, supported models, API endpoint, authentication method, data handling, pricing/rate limits, and regional availability.
- Explain whether the key is mandatory for image generation, text reasoning, or both.
- Offer a provider adapter so the owner can change providers without redesigning the Studio.
- Offer demo mode with clearly labeled sample data if no provider is connected.
- Never hard-code a provider key or model name as if permanently guaranteed.

## 4. Figma integration

Figma is optional. The core Studio must be able to create and store its own design decisions and previews without Figma.

If the owner enables Figma integration, first determine the exact use case (import, export, inspect files, or sync). Then verify the current official Figma API/OAuth requirements, scopes, rate limits, and account plan restrictions. Request only the minimum required authorization. Do not ask for a Figma API key merely because the word Figma appears in the workflow.

## 5. GitHub integration

GitHub is used for versioning the Studio source and its documentation, and may be used for exporting approved handoff documents if explicitly configured. The Studio must not require a GitHub token just to run locally.

If GitHub export is enabled:
- Explain the exact repository, branch, destination folder, and files to be written.
- Show a diff/preview before writing.
- Request least-privilege access.
- Never store a token in source code, logs, or exported handoff.
- Do not push to the production application branch automatically.
- Prefer a dedicated branch or pull request for future code changes.
- A design handoff commit is not permission to deploy or modify production.

## 6. Credential storage

- Use Windows Credential Manager or DPAPI-backed encryption for secrets at rest.
- Mask credentials in the UI.
- Never store secrets in plain text configuration, localStorage, source code, screenshots, logs, crash reports, prompt history, generated Markdown, JSON exports, or Git.
- Never send secrets to an AI model.
- Provide a clear remove/disconnect action.
- Test connection without printing the credential.
- If secure storage is unavailable, do not accept the secret; explain the limitation and offer a safe alternative.

## 7. Local WebView security

- Bind the local service to 127.0.0.1 only, not 0.0.0.0.
- Use an ephemeral or safely selected local port.
- Restrict WebView navigation to the Studio's local origin and explicitly approved external links.
- Block arbitrary remote scripts and unexpected navigation.
- Apply a strict Content Security Policy where applicable.
- Validate all IPC messages between WebView and desktop host.
- Do not expose filesystem access broadly to WebView JavaScript.
- Restrict file access to the Studio workspace and explicit user-selected import locations.
- Validate paths against traversal and symlink escape.
- Keep dependency versions pinned and scan dependencies.

## 8. Data sent to external services

Before sending prompts, screenshots, project metadata, or files to any external provider:
- Show what data will be sent.
- Explain why it is needed.
- Ask for consent.
- Allow the owner to redact or exclude sensitive content.
- Do not send production credentials, customer information, trading data, private account data, or unrelated repository files.

## 9. Integration status labels

Use clear labels:
- Required and connected.
- Required but missing.
- Optional and connected.
- Optional and not connected.
- Demo/fallback mode.
- Failed verification.

Do not enable Finish if a required dependency is missing unless the owner explicitly chooses a supported fallback and the exported handoff documents the limitation.
## 10. Temporary local host and preview process security

- Bind every local HTTP listener to 127.0.0.1 only.
- Allocate a free ephemeral port at runtime; never assume a fixed port is available.
- Restrict requests to the Studio's own local origin and validate the Host/Origin where appropriate. Use an unpredictable per-session token or equivalent local-session protection for privileged bridge operations.
- Do not expose the local service to LAN discovery, public interfaces, or remote access.
- The desktop host must supervise child processes and terminate them on Finish, cancellation, app close, or failure. Close browser contexts and release ports. Verify shutdown and report failures honestly.
- Do not rely only on a browser tab closing to stop a server process.
- On crash/restart, use a safe recovery mechanism to detect and clean up only processes demonstrably owned by this Studio instance. Never kill unrelated processes merely because they use a similar port.
- Keep preview runtime separate from production and restrict its file/network access.
- Treat preview HTML, CSS, JavaScript, generated assets, and AI output as untrusted. Apply sandboxing, content security policy, and strict IPC validation.
- Any video recording must be stored locally in the Studio workspace by default and must not include credentials, private customer data, or unrelated desktop content.
