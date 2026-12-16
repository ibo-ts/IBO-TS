# Railway OpenCode Audit Worker

This folder is a deployment scaffold for a **read-only repository auditor**. It is intentionally separate from the IBO-TS API/backend service.

## Architecture

- Railway Cron service runs this worker on a schedule and exits after one dispatch.
- The worker reads `COMMAND_QUEUE.md`, claims at most one allowlisted pending task, downloads the private repository into an isolated temporary workspace, and invokes `opencode run`.
- OpenCode runs with the local `opencode.jsonc` policy: repository reads and a tiny Git inspection allowlist only; all edits and all other shell commands are denied.
- The worker publishes the result under `OPENCODE_DEBUG_AUDIT/REPORTS/`, appends a sanitized event to `LOGS/agent-events.jsonl`, and updates the queue.
- GitHub credentials are used by the worker process only and are removed from the child OpenCode environment.

**Initial allowlist is AUD-001 only.** Do not expand it until the read-only run is validated. This scaffold does not implement source-code fixes, deployment, exchange/API calls, production access, or autonomous merge.

## Railway setup (manual; not yet provisioned)

Create a **new service** in the existing Railway project. Do not attach this worker to the existing API service.

1. Source: private repository `ibo-ts/IBO-TS`, branch `audit/opencode-debug-handoff-2026-12-17`.
2. Root Directory: `/OPENCODE_DEBUG_AUDIT/RAILWAY_WORKER`.
3. Builder: Dockerfile (detected automatically).
4. Service type: Cron Job; schedule: `*/15 * * * *` (UTC). Railway requires at least five minutes between cron runs. This job must exit after each dispatch.
5. Set the variables below as Railway service secrets/variables. Never put secret values in GitHub.
6. Deploy only this new worker service after reviewing its build and variables. Do not redeploy or modify the existing IBO-TS API service.

### Required variables

| Variable | Purpose |
|---|---|
| `GITHUB_TOKEN` | Fine-grained repository token with Contents read/write for this repository only. Prefer a short-lived GitHub App installation token if you have a token broker. Do not reuse a broad classic PAT if a narrower token can be issued. |
| `GITHUB_REPOSITORY` | `ibo-ts/IBO-TS` |
| `AUDIT_BRANCH` | `audit/opencode-debug-handoff-2026-12-17` |
| `TASK_ALLOWLIST` | `AUD-001` initially; exact comma-separated task IDs only. |
| `OPENCODE_MODEL` | OpenCode model identifier in `provider/model` form. |
| Provider API credential | Add the provider's documented environment variable as a Railway secret (for example, the provider key required by the chosen OpenCode model). The worker never prints it. |

Optional: `MAX_RUNTIME_SECONDS` (default 1200; max 1800).

**Do not add** exchange credentials, live API keys, production database URLs, Cloudflare write credentials, Railway control-plane credentials, or the user's existing broad PAT to this worker.

## Safety model

- Read-only audit tasks only. OpenCode cannot edit files, commit, push, deploy, or access external directories.
- Worker can only publish Markdown reports, append sanitized event metadata, and update the audit queue on the dedicated audit branch.
- No access to production services, user records, live accounts, trading endpoints, or secrets in repository files.
- `AUD-001` is the only permitted task by default. Keep other tasks blocked until the owner reviews the first report and deliberately expands the allowlist.
- One task per Cron run; no recursive trigger from report commits. The Cron schedule is the only scheduler.
- A GitHub Contents API SHA conflict causes the run to stop rather than overwrite a concurrent change.

## First-run acceptance test

After configuring the new service, manually trigger one Cron run and verify:

1. Worker logs show only task ID, status and sanitized error summaries (never token values).
2. `REPORTS/FILE_COVERAGE.md` appears on the audit branch.
3. `LOGS/agent-events.jsonl` receives one event.
4. `COMMAND_QUEUE.md` marks AUD-001 DONE only after the report is committed.
5. No source files, `main`, production settings, or trading/analysis code changed.

If any check fails, disable the Cron schedule and inspect the worker logs before retrying.

## Important Railway behavior

Cron schedules use UTC, must be at least five minutes apart, and the process must exit on completion. If a previous run is still active, Railway skips the next scheduled run. This worker uses a 15-minute cadence as a conservative starting point.

Official references:
- Railway Cron Jobs: https://docs.railway.com/cron-jobs
- Railway Dockerfiles: https://docs.railway.com/builds/dockerfiles
- OpenCode CLI automation: https://opencode.ai/docs/cli/commands
- OpenCode permissions: https://opencode.ai/docs/permissions
