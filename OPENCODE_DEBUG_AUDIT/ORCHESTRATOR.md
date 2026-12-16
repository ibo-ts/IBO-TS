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


## Execution runtime — Railway (owner-confirmed)

The owner confirms that OpenCode is already running continuously on Railway. Treat that existing Railway-hosted OpenCode runtime as the intended execution host; do not propose GitHub Actions, Colab, or a new server as the default runtime.

Before enabling the worker loop, identify the exact Railway project, environment, service, start command, persistent-storage needs, and current resource limits. Do not assume the OpenCode runner is the IBO-TS production API service: verify service identity and keep the agent runner isolated from the production backend where possible.

Recommended runtime behavior:
- Run one bounded audit task per worker dispatch, then return to an idle/polling state.
- Use a durable task ledger (GitHub queue/report commits or a dedicated durable store) so restarts do not lose task state.
- Use a single-worker lock/lease, idempotency key per task, bounded retries, timeout, and heartbeat.
- Trigger on queue changes and/or a modest scheduled poll; ignore the worker's own report/log commits as triggers unless they represent a new explicit task event.
- Persist sanitized logs and reports in this repository's `OPENCODE_DEBUG_AUDIT/REPORTS/` and `LOGS/` paths.
- If Railway restarts the worker, resume from the last durable task state; never rerun a completed task automatically.
- Keep GitHub, Cloudflare and Railway credentials in Railway's secure variables/secret facilities or native MCP connection flow. Never write secret values to Git.
- Start with repository read-only inspection. Any Cloudflare/Railway production write, deploy, restart, DNS or environment-variable mutation still requires separate owner approval.

Do not alter the existing OpenCode service's start command, resource allocation, environment variables, volumes, networking, or deployment settings until the exact service has been identified and the owner has approved the specific change. The fact that OpenCode runs on Railway is runtime context, not authorization to reconfigure it.


## Continuous autonomous review-and-dispatch mode (owner-authorized)

The owner explicitly authorizes editing this orchestrator to support a continuous, bounded audit/fix/verify cycle. This section supersedes the earlier instruction in step 10 to wait after every ordinary, low-risk task. It does NOT supersede any safety boundary or production approval requirement.

### Required loop
1. At startup, inspect the queue, newest reports, event ledger, branch state, and current task lease.
2. Claim exactly one eligible task using an atomic/single-worker lease. Never run two tasks concurrently.
3. Produce a plan and baseline evidence, then execute only the task's approved scope.
4. Run relevant isolated tests and perform a separate self-review pass over the diff, test output, and report. Check for regressions, scope creep, secret leakage, missing evidence, and protected-path changes.
5. Write the result report and append a sanitized structured event. Commit/push only to the dedicated audit/fix branch.
6. Re-read the just-written report and event as persisted from GitHub; do not rely solely on local memory or an uncommitted workspace.
7. If the task is low-risk, fully evidenced, tests pass, and the self-review finds no blocker, automatically select and dispatch the next eligible queue item.
8. If tests fail, evidence is incomplete, confidence is low, or a blocker is found, create a follow-up task/report and continue only with independent safe diagnostics. Do not repeatedly retry the same failing operation; use bounded retries.
9. Pause for owner approval before production writes, deployment/restart, DNS or environment changes, main-branch writes/merge, destructive operations, financial/trading actions, or any protected strategy/signal/scanner/analysis modification.
10. Continue until all eligible tasks are complete or a genuine approval/access/technical blocker remains. Publish a final coverage matrix and consolidated report.

### Review roles
- **Executor:** performs one scoped task and records evidence.
- **Reviewer:** a separate pass (fresh context where supported) checks the diff, tests, report quality, security boundaries, and acceptance criteria. The reviewer must not approve its own unreviewed claims.
- **Dispatcher:** updates queue state and selects the next task only after review gates pass.
- **External coordinator:** if a separately configured ChatGPT/API review endpoint exists, submit the report and wait for its signed/traceable decision before dispatching the next task when that integration is explicitly enabled. Never assume this chat assistant can receive GitHub events or wake itself from a commit. If no external endpoint is configured, label the review as OpenCode internal review; do not represent it as ChatGPT review.

### Event and scheduler requirements
- Trigger on explicit queue/task events and a modest scheduled recovery poll.
- Ignore commits that only update reports/logs unless they contain a new task or approval event.
- Use a unique idempotency key per task attempt, lease expiry/heartbeat, bounded retry count, execution timeout, and dead-letter/blocker state.
- Persist state before and after every task. On restart, recover the lease and resume safely without duplicating completed work.
- Prevent recursive webhook loops with event-type filters and commit/path guards.
- Never store raw credentials in the repository, event payloads, or logs.

### Acceptance test
Demonstrate two consecutive harmless test tasks without a human dispatch between them: task A is claimed, executed, independently reviewed, reported and committed; the persisted event causes task B to be claimed and completed; duplicate delivery does not execute either task twice; restart recovery does not duplicate completed work. Record exact run IDs, commit SHAs, timestamps, test evidence, and limitations in `REPORTS/TEST-RESULT.md`.

A successful OpenCode internal review is not proof that an external ChatGPT review occurred. The latter requires a separately deployed and authorized integration endpoint.
