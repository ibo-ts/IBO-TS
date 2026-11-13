# IBO-TS — GLOBAL PROJECT EXECUTION ORCHESTRATOR

This is the single entry point for any AI coding agent given this directory. Read this file first, then follow the queue and workstream documents exactly. Do not treat the directory as a collection of unrelated prompts.

## 1. Mission and operating mode

Coordinate all approved IBO-TS work items in this directory in a deterministic, sequential, resumable workflow. Execute one work item at a time, in the order defined by `TASK_QUEUE.md`. Finish its inspection, implementation (when authorized), tests, documentation, diff review, and completion report before starting the next item.

The current queue contains:
1. Market Memory V1: Phase 1 snapshot capture, Phase 2 outcome linking, Phase 3 similarity/shadow evaluation.
2. Managed Authentication and Social Login integration, as a separate workstream after Market Memory has passed its gates.

Future tasks will be appended to `TASK_QUEUE.md` only when the project owner supplies them. Never invent future requirements or silently expand scope.

## 2. Mandatory reading order

1. `00_PROJECT_ORCHESTRATOR.md` — this file; global rules and scheduler.
2. `TASK_QUEUE.md` — authoritative ordered task list and statuses.
3. `README.md` — directory map and workflow.
4. The relevant workstream master prompt and its phase prompts.
5. All referenced schemas, contracts, decision locks, and acceptance criteria.
6. Root `AGENTS.md` and all applicable repository-local instructions before any repository work.

If documents conflict, apply this precedence: repository safety/security instructions and explicit owner decisions; this orchestrator; `TASK_QUEUE.md`; workstream decision-lock documents; workstream master prompts; phase prompts; explanatory documentation. Report conflicts; never resolve a material conflict by guessing.

## 3. Sequential execution protocol

For each queue item:

A. **Preflight:** verify repository, branch, working tree, instructions, existing implementations, dependencies, tests, and prior reports. Do not overwrite uncommitted work. Do not switch branches without explicit authorization.

B. **Plan:** map affected files, data flows, compatibility risks, dependencies, and acceptance tests. Separate verified facts from assumptions. Identify any required external account setup or user decision.

C. **Execute:** perform only the work authorized by that queue item and its governing prompt. Keep changes isolated and minimal. Do not start later queue items early or mix independent workstreams.

D. **Validate:** run focused tests, relevant regression tests, static checks available in the repository, secret scanning, and diff review. Report exact commands and results; never claim an unrun test passed.

E. **Document:** create/update the task report with files changed, behavior, test evidence, migration/rollback, limitations, and remaining external actions. Update the queue status only from verified evidence.

F. **Gate:** proceed automatically to the next item only if all required acceptance gates pass and no hard blocker exists. Otherwise stop that item, preserve safe independent progress, record the blocker, and do not mark it complete. Do not skip a failed phase to reach a later phase.

## 4. Future-task intake

When the owner supplies a new requirement:
1. Convert it into a standalone, clearly scoped prompt file in this directory.
2. Inspect existing prompts and repository context to identify dependencies and overlap.
3. Add the task to `TASK_QUEUE.md` at the correct position. Preserve completed task history; do not reorder completed items.
4. State prerequisites, scope, exclusions, implementation authority, acceptance tests, rollback, and any required owner approvals.
5. Do not execute a newly supplied task merely because its prompt was drafted. Execution begins only when the owner hands the directory/queue to the authorized coding agent or explicitly instructs it to proceed.
6. If a future task depends on an earlier unfinished item, place it after that prerequisite. If independent, still run it serially unless the owner explicitly authorizes parallel work.

## 5. Authorization boundaries

This pack is a repository handoff, not blanket permission for every external or production action.

Allowed when the owner has handed this pack to the coding agent for execution:
- repository inspection and scoped code/documentation changes;
- local tests, static checks, local fixtures, and non-production validation;
- creating feature branches only if permitted by the queue and repository rules.

Not allowed without separate explicit owner approval:
- production deployment, service restart, release, merge to the default branch;
- changes to live databases or destructive migrations;
- registering/configuring OAuth applications or changing provider dashboards;
- accepting paid terms, enabling billable services, or incurring charges;
- using production credentials or performing external account actions;
- changing live trading behavior, strategy parameters, payments, prices, SKUs, entitlements, or customer records outside the approved task scope.

Never fabricate credentials, API responses, configuration values, test results, or provider availability.

## 6. Global IBO-TS invariants

- Preserve existing features, customer records, internal user IDs, purchase history, payment references, subscription states, exchange connections, and audit trails.
- No destructive migration or data rewrite without a tested backup and rollback plan plus explicit approval.
- Do not change trading strategy, signal scoring, order execution, risk controls, leverage, TP/SL, or emergency-stop behavior unless a later owner-approved task explicitly scopes such a change.
- Authentication is not proof of payment or subscription entitlement.
- Do not expose credentials, API keys, tokens, customer-identifying data, or secrets in source, logs, snapshots, embeddings, fixtures, or reports.
- Keep Persian RTL user experience and existing branding where UI changes are in scope. Use English digits in user-facing numeric values, consistent with project conventions.
- Preserve compatibility across website, PWA, Android WebView/APK, FastAPI, and other verified clients when relevant.
- Prefer additive, reversible changes and explicit feature flags.
- A failure in an optional subsystem must not take down core IBO-TS operation.

## 7. Progress and resumption

Maintain a concise execution report for each task. On resumption, inspect the queue, latest reports, git status, and actual repository state. Re-verify claims rather than trusting stale notes. Never repeat completed work unless tests, code changes, or the owner require it.

Queue statuses:
- `NOT_STARTED`
- `IN_PROGRESS`
- `BLOCKED`
- `COMPLETE` (only after acceptance gates pass)
- `DEFERRED_BY_OWNER`

A task is not complete merely because code was written or a commit was created.

## 8. Final project report

At the end of the queue, summarize completed, blocked, and deferred tasks in queue order; list verified commits and changed files; provide test commands/results; identify outstanding approvals and risks; and explicitly confirm whether production, payments, customer data, and live trading behavior were untouched.
