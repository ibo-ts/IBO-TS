# Railway OpenCode Worker & Scheduler — Deployment Plan

Status: repository scaffold only; Railway resource has NOT been provisioned from this session.
Repository: ibo-ts/IBO-TS
Branch: audit/opencode-debug-handoff-2026-12-17
Working directory: OPENCODE_DEBUG_AUDIT/

## Recommended Railway topology

Use a dedicated Railway Cron service named `ibots-opencode-audit-worker`, separate from the production API service. Do not attach it to or replace the current IBO-TS backend.

Initial schedule: `*/10 * * * *` (every 10 minutes, UTC). This is a conservative polling cadence; Railway requires at least 5 minutes between scheduled runs. A Cron service must finish its task and exit. If a prior run is still active, Railway skips the next run. This gives a natural overlap guard, but the worker must also use a GitHub-backed lease/lock and idempotency key.

The worker processes at most ONE pending queue item per run, writes its plan/result under `OPENCODE_DEBUG_AUDIT/REPORTS/`, appends a sanitized event to `LOGS/agent-events.jsonl`, updates the queue status, and exits. A report/log commit must NOT itself enqueue another run. A later cron tick checks for the next pending item. Never use an unbounded recursive webhook loop.

## Runtime contract

- Source checkout: private repository `ibo-ts/IBO-TS`, branch `audit/opencode-debug-handoff-2026-12-17` during validation. Do not target `main` for worker writes.
- OpenCode automation: use the supported non-interactive `opencode run` command. Run with standalone/private server mode where appropriate. Pin and verify the OpenCode CLI version in the image; do not install an unpinned `latest` at every run.
- Model/provider credentials are supplied only as Railway service variables through the secure dashboard/MCP variable flow. Never place values in Git, build args, command-line arguments, logs, reports, or chat.
- GitHub authentication must be a narrowly scoped fine-grained token or GitHub App installation with access only to this repository and only the permissions required to read the queue and create/update files/branches/commits. Never reuse a broad classic PAT if a narrower mechanism is available.
- Do not give the worker permission to merge PRs, push to `main`, change branch protection, alter GitHub Actions secrets, or access unrelated repositories.
- Cloudflare and Railway MCP credentials are not copied into the worker. The worker must request separate owner-approved connections for diagnostics; production writes remain disabled by default.
- Run in a non-root container, with a writable scratch workspace only, bounded CPU/memory/time, a single-run lock, and sanitized structured logs.
- Do not mount production API data, exchange credentials, user databases, Android signing keys, or local developer home directories.

## Suggested Railway service configuration

Create a *new* Cron service from this repository and branch, with service root `OPENCODE_DEBUG_AUDIT/worker` once the worker implementation and tests have been reviewed. Configure its Cron Schedule in Railway service Settings as `*/10 * * * *` (UTC). Its start command should invoke the worker entrypoint and exit after one task. Do not use a permanently running in-process scheduler inside a Cron service.

Do not create the Railway service until the worker source, Docker build, permission policy, and isolated tests are present and reviewed. Do not configure production secrets until the owner has confirmed the exact variable names and access scopes.

## Required environment variable NAMES (values must be entered securely in Railway)

- `GITHUB_REPOSITORY` = `ibo-ts/IBO-TS`
- `GITHUB_WORK_BRANCH` = `audit/opencode-debug-handoff-2026-12-17`
- `GITHUB_TOKEN` = repository-scoped GitHub App token or fine-grained token (secret)
- `OPENCODE_PROVIDER_API_KEY` = model provider credential (secret; map to the provider-specific variable expected by OpenCode)
- `OPENCODE_MODEL` = explicitly selected provider/model identifier
- `WORKER_MAX_RUNTIME_SECONDS` = bounded per-task runtime
- `WORKER_MAX_TASKS_PER_RUN` = `1`
- `WORKER_DRY_RUN` = `true` for initial validation

Never add these values to `.env` committed to Git. Do not print their values when validating configuration.

## Permission policy for the OpenCode agent

Default deny for shell/network/deploy/production operations unless explicitly allowlisted. Allow repository reading and changes only inside the audit workspace and designated report/approved-fix paths. Require owner approval before:
- any change to trading strategies, scanners, signal generation, indicators, market-analysis calculations or outputs (these are prohibited by this project scope);
- modifying production API, website, PWA, Android release, Cloudflare or Railway resources;
- changing DNS, environment variables, secrets, billing, service availability, or deployment targets;
- merging a PR or writing to `main`;
- migrations, destructive commands, or tests that contact production.

The worker may perform read-only diagnostics and isolated local tests. It must not place orders, access live exchange accounts, or perform financial actions.

## Event and report schema

Each run has a UUID `run_id` and stable `task_id`. Each task follows:
PENDING -> IN_PROGRESS -> DONE | FAILED | BLOCKED_ACCESS | BLOCKED_OWNER.

Before work: create `REPORTS/TASK-<id>-PLAN.md`.
After work: create `REPORTS/TASK-<id>-RESULT.md`.
Append one JSONL event with UTC timestamp, run_id, task_id, status, branch, report path, commit SHA, tests summary and blocker. Redact secrets and personal data.

Use a lease with expiry and compare-and-swap semantics to avoid two workers taking the same task. On timeout, mark the task BLOCKED/FAILED with evidence; do not blindly retry mutations. Retries must be bounded and idempotent.

## Deployment gate / current blockers

This repository scaffold is not yet a running worker. Before deployment:
1. Implement worker code and unit tests in this folder.
2. Verify OpenCode CLI installation/version and provider configuration in a disposable container.
3. Validate queue parsing, lease handling, branch-only writes, log redaction, timeout handling and clean exit.
4. Add a dry-run run that reads AUD-001 but cannot write code changes.
5. Connect Railway and inspect the target project/environment/service inventory read-only.
6. Confirm the new service will be isolated from the existing production API and identify the target Railway project/environment.
7. Ask the owner to enter the required secrets through Railway's secure variable UI; do not request secret values in chat.
8. Obtain explicit owner approval before creating the Railway service or enabling scheduled execution.

## Official references

- Railway Cron Jobs: https://docs.railway.com/cron-jobs
- Railway OpenCode cloud agent: https://docs.railway.com/cloud-agents/opencode
- OpenCode CLI automation: https://opencode.ai/docs/cli/
- OpenCode CLI commands: https://opencode.ai/docs/cli/commands

Note: Railway Cloud Agent (interactive persistent development VM) and Railway Cron Job (short-lived scheduled worker) are distinct products. This project plan chooses a dedicated Cron service for bounded queue processing; the existing production API remains separate.
