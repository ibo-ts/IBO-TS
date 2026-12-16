# IBO-TS OpenCode Audit Orchestrator

## Purpose
Coordinate a repeatable, evidence-driven audit/fix/verify cycle between OpenCode and the repository. All work is tracked in this directory. The agent must read this file and `README.md` before acting.

## Mandatory cycle
1. Read `README.md`, this file, `COMMAND_QUEUE.md`, and the newest entries in `REPORTS/` and `LOGS/`.
2. Select exactly one pending task from `COMMAND_QUEUE.md`. Do not invent or silently expand scope.
3. Inspect the relevant code and dependencies. Establish evidence and baseline tests before editing.
4. Write a plan to `REPORTS/TASK-<id>-PLAN.md`; include scope, files, risks, tests, and expected behavior.
5. Implement only the approved task in a dedicated branch. Never modify trading strategy, signal-generation, scanner calculations, analysis formulas, or outputs.
6. Run isolated tests. Never run destructive tests or tests against production systems.
7. Write `REPORTS/TASK-<id>-RESULT.md` with changed files, exact commands, exit codes, test output summary, unresolved issues, and commit SHA.
8. Append a structured event to `LOGS/agent-events.jsonl` and update task status in `COMMAND_QUEUE.md`.
9. Stop and request owner approval for any production-impacting, security-sensitive, ambiguous, or out-of-scope change.
10. Wait for a new explicit dispatch/approval before starting another task. No infinite self-triggering loop.

## Safety boundaries
- Never expose secrets or values from environment variables, API tokens, private keys, passwords, keystores, or credential stores.
- Do not print secret values in logs or reports. Use GitHub Actions secrets and official MCP authorization flows only.
- The owner's willingness to provide GitHub, Cloudflare, Railway, website, PWA, app, and API access is not proof that access has been granted. Request each needed connector and permission explicitly through the supported secure flow.
- Read-only inspection is the default for Cloudflare and Railway. Do not deploy, restart, scale, alter DNS, change environment variables, or mutate production resources without a separate explicit owner approval.
- Do not push to `main`, merge PRs, or change branch protections.
- Do not run trading, financial, exchange-order, or live-account actions.
- Never claim full coverage until `REPORTS/FILE_COVERAGE.md` accounts for every tracked file.

## Access scope
The owner is willing to authorize the agent to inspect and manage the IBO-TS website, web app, PWA, Android app, and API integrations, and to provide GitHub MCP (including main-branch context), Cloudflare MCP, Railway MCP, and other necessary non-secret project data. This is permission to request scoped access, not blanket approval to mutate production. Request least-privilege access and explain why each connector/resource is needed.

## Scheduler/event semantics
The intended process is event-driven and resumable:
- New task/approval event -> process one task.
- New result/log commit -> review result and decide next task.
- Explicit owner approval -> unlock the named sensitive action only.
- Scheduled heartbeat -> check for pending work and stale runs; do not create tasks or repeat completed work.
- On failure or missing permission -> record a blocker and stop.

A scheduler must not recursively trigger itself on its own log/report commits. Use concurrency locks, bounded retries, idempotency keys, and a maximum of one task per dispatch. A human approval is required to continue after any blocked or high-risk task.

## Completion criteria
A task is complete only when its result report exists, tests and evidence are recorded, no protected trading/analysis logic was changed, and the corresponding queue item is marked complete. Overall audit completion additionally requires complete file coverage and a final consolidated report.
