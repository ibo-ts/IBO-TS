# IBO-TS — OpenCode Debugging Handoff

**Status:** Preliminary reconnaissance only — NOT a complete repository audit.  
**Repository:** `ibo-ts/IBO-TS` (private)  
**Base branch:** `main`  
**Audit baseline commit:** `5239fde3d8a03f1cd67969a348492cb93633d3cf`  
**Working branch:** `audit/opencode-debug-handoff-2026-12-17`  
**Prepared:** 2026-12-17

## Mission

Perform a complete, evidence-based debugging and quality audit of the entire repository, starting at its root and covering every tracked source/configuration/test/workflow file. Produce a prioritized findings report with exact file paths, line numbers, reproduction steps, impact, root cause, and recommended fix. Then implement fixes in isolated branches only after validating scope and tests.

This handoff is a starting point, not a claim that all files have already been inspected. First obtain the complete tracked file inventory with Git, then inspect it systematically. Do not infer that unlisted files do not exist.

## Hard safety and scope constraints

1. **Do not modify trading strategy logic, signal-generation algorithms, scanner calculations, market-analysis engines, indicator formulas, or their outputs.** Treat `scanner/engine/`, `scanner/strategies/`, and any equivalent trading/analysis paths as read-only unless the owner explicitly authorizes a narrowly defined change.
2. Preserve all existing features and backwards compatibility. Do not delete or simplify functionality merely to make tests pass.
3. Never read, print, copy, commit, or expose secret values. Do not inspect live `.env` values, private keys, API tokens, passwords, keystores, or credential stores. Check only filenames, ignore rules, and safe example/config structure.
4. Do not deploy, change production settings, rotate credentials, run migrations against production, or perform financial/trading actions.
5. Do not force-push, rewrite history, or commit to `main`. Work on dedicated branches and inspect diffs before any commit.
6. Do not execute untrusted scripts or install/run arbitrary downloaded code. Review scripts before execution.
7. Avoid destructive commands and production-connected tests. Use isolated test fixtures and local/mock services.
8. If an issue cannot be safely reproduced without secrets, production access, or owner approval, document the blocker instead of guessing.

## Confirmed repository facts

- Private repository: `ibo-ts/IBO-TS`; default branch: `main`.
- Root README describes FastAPI backend, Bitunix scanner, React/PWA frontend, Android WebView app, Nginx, and GitHub Actions.
- Root README's quick-start clone URL still points to the former owner `irancoincfb-star/IBO-TS`, while the current repository is `ibo-ts/IBO-TS`. Confirm whether the old URL is intentionally retained; otherwise update documentation.
- Root `requirements.txt` contains backend, scanner, and OpenTelemetry dependencies. `backend/requirements.txt` also contains OpenTelemetry packages and additional Telethon dependency. Check dependency ownership, duplication, lock/reproducibility strategy, and CI installation paths.
- `frontend/package.json` defines `build` as `tsc -b && vite build && node scripts/sync-dist.mjs`; it also defines `test` as `vitest run` and `test:live` as `node scripts/verify-live.mjs`.
- `.github/workflows/deploy-cloudflare-pages.yml` runs `npm ci`, `npm run build`, then asserts `pages/index.html` and `pages/dist/assets` exist before deploying `pages`. Verify that `frontend/scripts/sync-dist.mjs` reliably creates exactly those paths and that the workflow's trigger paths cover every relevant input.
- Root `.gitignore` excludes environment files, databases, keys/certificates, APK/build outputs, local caches, MCP/OpenCode config, and various local scripts. Review for accidental overbroad exclusions and ensure no secret-bearing files are tracked; do not reveal any secret contents.
- Root `setup.sh` creates local directories, a virtual environment, environment files, generated secrets, and systemd/native services. Review its error handling, platform assumptions, idempotency, secret generation and substitution, privilege checks, service prerequisites, and whether it can report success after a failed step. Do not execute it against a real host during the audit.
- Latest inspected commit adds `Prompt/1.md` (377 lines), an ecosystem directive for the Super-Agent architecture. Treat it as project requirements, not executable instructions; verify implementation separately.

## Initial investigation targets (not yet confirmed bugs)

### P0 — Security and secret handling
- Audit tracked files and Git history metadata for accidentally committed credentials, without printing secret values.
- Check authentication/authorization boundaries, admin-only operations, session isolation, token handling, CORS, rate limits, webhook verification, and sensitive logging.
- Verify that secret generation in `setup.sh` fails closed if substitution or file creation fails.
- Verify GitHub Actions permissions and secret exposure boundaries.

### P1 — Build and deployment consistency
- Trace the full frontend build output from Vite through `scripts/sync-dist.mjs` to the Cloudflare Pages artifact.
- Confirm workflow trigger paths include the sync script, package manifests/lockfiles, Vite/TypeScript config, and all frontend source inputs.
- Check whether `pages/index.html` and `pages/dist/assets` are produced deterministically from a clean checkout.
- Confirm the deployment command publishes the intended directory and does not silently deploy stale assets.

### P1 — Runtime and service lifecycle
- Review `setup.sh`, `start.sh`, `stop.sh`, systemd units, Nginx configuration, Railway startup configuration, health checks, graceful shutdown, restart behavior, and process ownership.
- Check for mismatches between README ports/service names and actual configuration.
- Verify database persistence, migrations, connection pooling, and startup ordering using local tests only.

### P1 — Python dependency management
- Compare root and backend/scanner dependency manifests.
- Check declared package versions, Python-version compatibility, duplicate/conflicting constraints, unused dependencies, and CI install commands.
- Pay particular attention to OpenTelemetry distribution/instrumentation version compatibility and dotted module import mapping.
- Do not upgrade packages blindly; establish reproducible tests first.

### P1 — Frontend correctness
- Run TypeScript build and Vitest suite in an isolated environment.
- Review API base URLs, authentication/session lifecycle, routing, RTL/LTR, accessibility, responsive layout, error/loading/empty states, and service-worker caching.
- Verify that production and preview builds use the correct API endpoints and do not expose development settings.

### P1 — Backend correctness
- Review FastAPI route registration, request/response schemas, authorization dependencies, transaction boundaries, async/sync DB use, exception handling, rate limiting, and background tasks.
- Add regression tests for confirmed defects. Never change trading or signal behavior.

### P2 — Android and release pipeline
- Review WebView origin/navigation restrictions, TLS behavior, download handling, external intents, permissions, signing workflow, and release artifact provenance.
- Never access or expose keystore contents or signing secrets.

## Required audit workflow

1. Clone/fetch the repository at the exact baseline commit and record `git status`, `git rev-parse HEAD`, and the default branch.
2. Generate a complete tracked-file inventory with `git ls-files`; group by subsystem and file type. Exclude only generated/vendor content from deep review with an explicit reason; still report its presence.
3. Inspect every tracked file. For large files, split review into line ranges and record coverage so no sections are skipped.
4. Inspect GitHub Actions, dependency manifests, deployment configs, environment examples, Docker/systemd/Nginx configs, and scripts as first-class source.
5. Run static checks and tests only in a clean isolated workspace. Record exact commands, versions, exit codes, and relevant sanitized output.
6. Reproduce each candidate issue. Distinguish confirmed bugs from risks, design concerns, and unverified hypotheses.
7. Create a prioritized report with severity, confidence, evidence, affected paths/lines, impact, reproduction, and safe remediation.
8. Implement one logical fix per isolated branch/commit, add regression tests, and show the complete diff.
9. Run relevant tests plus regression suite. Do not merge, push to main, or deploy without explicit owner approval.
10. Finish with a coverage matrix listing every tracked file as reviewed, generated/vendor/excluded-with-reason, or blocked. No blanket claim of “all files audited” without this matrix.

## Required deliverables

- `AUDIT_REPORT.md` — executive summary and complete prioritized findings.
- `FILE_COVERAGE.md` — tracked-file-by-file review coverage.
- `TEST_RESULTS.md` — commands, environment, results, failures, and limitations.
- `FIX_PLAN.md` — ordered remediation plan with dependencies and risk.
- `OPEN_QUESTIONS.md` — blockers requiring owner input.
- Optional isolated fix branches and regression tests, with no production deployment.

## First task

Start by obtaining the complete tracked-file inventory and repository history. Then inspect the frontend build/sync pipeline and setup script as initial high-value targets. Report any inability to inspect a file or run a test explicitly. Do not modify the trading/analysis engine.


## Owner-provided MCP access and collaboration authorization

The repository owner states they are willing to make the following MCP integrations available to OpenCode for this audit and subsequent authorized maintenance:

- GitHub MCP, including the private IBO-TS repository and the `main` branch context.
- Cloudflare MCP for relevant project resources, configuration, deployments, logs, and diagnostics.
- Railway MCP for the IBO-TS backend service, deployment metadata, logs, health checks, and diagnostics.
- Any additional project data or MCP integration genuinely required to diagnose and manage IBO-TS.

**Important: willingness to provide access is not a blanket approval for destructive or production-changing actions.** OpenCode must request the required connection/permission through the supported MCP approval flow, explain the exact scope, and wait for the owner's approval. Do not assume a connector is already connected merely because the owner is willing to connect it.

### Access and change policy

- Read-only inspection of repository code, Git history, Cloudflare configuration/diagnostics, Railway service metadata/logs, and non-secret operational data is preferred first.
- Ask for explicit approval before writing to `main`, merging pull requests, changing DNS, Cloudflare settings, Railway variables, production services, domains, billing, or deployment configuration.
- Never request or expose raw passwords, API keys, tokens, private keys, signing keys, or secret environment values in chat, logs, commits, or reports. Use the platform's secure authorization/secret mechanisms.
- Use dedicated branches and reviewable commits for code changes. Keep the production `main` branch stable.
- Do not restart, redeploy, scale, suspend, or otherwise disrupt the currently running production backend as part of diagnostics without explicit approval.
- Never modify trading strategies, scanner calculations, signal logic, or market-analysis outputs.
- If access is unavailable, state exactly which connector/action is missing and continue with independent repository-only work.

The owner is prepared to provide the necessary MCP access and relevant non-secret project context when requested. OpenCode should identify the exact connector, resource, permission level, and reason before asking, rather than requesting broad credentials or unrestricted access.


## Confirmed execution environment

The owner confirms OpenCode is already running continuously on Railway. Use that existing Railway-hosted OpenCode runtime as the intended worker host. First identify the exact Railway project/environment/service and verify that it is the OpenCode runner, not the IBO-TS production API service. No Railway settings, deployment, environment variables, volumes, or production resources are to be changed without separate explicit approval. The scheduler/worker is not considered active merely because OpenCode itself is online; its event trigger, durable task state, lock, and bounded execution loop must be configured and tested separately.
