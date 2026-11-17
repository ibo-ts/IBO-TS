# V1-11 — Authorized Release and Controlled Deployment

## 1. Purpose

Define a controlled, auditable procedure for a release or deployment that the owner has explicitly authorized. This prompt is not standing permission to publish, deploy, submit to an app store, modify production, or perform financial/trading operations.

## 2. Strict action-specific authorization

Do not begin release actions until the owner has explicitly approved, in the current task context:
- Exact target environment and destination.
- Exact source branch and commit SHA.
- Exact artifact filename, platform, and verified checksum.
- Exact action: merge, VPS deployment, PWA/browser release, APK distribution, or named store submission.
- Scope of the release and any excluded components.
- Approved execution window.
- Backup/snapshot and rollback plan.
- Monitoring owner/contact and stop conditions.

Approval for one action, platform, artifact, or environment does not authorize another. A build approval is not deployment approval. Store upload is not store approval or public availability. If the instruction is ambiguous, do not act.

## 3. Pre-release verification

Before any authorized action:
- Re-fetch and verify the approved source commit and artifact checksum.
- Confirm the working tree and deployment source match the approved commit.
- Confirm V1-06, V1-08, V1-09, and V1-10 reports and their approval references.
- Confirm there are no unresolved Critical/High blockers unless the owner has explicitly accepted the specific risk in writing.
- Confirm backups/snapshots exist and that their timestamp, scope, and restoration procedure are known.
- Confirm health checks, logs, monitoring, and rollback procedure are available.
- Confirm environment variables are configured by the authorized operator without printing their values.
- Confirm no unapproved changes to backend APIs, authentication, payments, subscriptions, wallets, exchange connections, orders, scanner, risk controls, or Android bridges are included.

If any check fails, stop. Do not make an unapproved change to force the release through.

## 4. Execute only the authorized action

Use the repository's and hosting provider's documented workflow. Do not invent commands or assume the environment is Linux. The current deployment environment may be Windows; determine the actual target and use its verified procedure.

For a merge:
- Verify the exact source and target branches and expected head SHA.
- Review the diff and checks.
- Merge only if merge is explicitly authorized.

For VPS deployment:
- Verify host, application directory, service/process identity, backup, deployment method, and health-check procedure.
- Deploy only the approved artifact/commit.
- Avoid unrelated service restarts or configuration changes.
- Do not expose remote access credentials or secrets in logs.

For app-store distribution:
- Treat package upload, review submission, approval, staged rollout, and public availability as separate states.
- Submit only the approved artifact to the explicitly named store and track the returned status.
- Do not claim approval or publication until the store confirms it.

For PWA/browser release:
- Change only the explicitly approved target.
- Verify origin, HTTPS, cache invalidation, service-worker update behavior, and rollback route.
- Do not change DNS/CDN settings unless specifically included in the authorization.

## 5. Financial and user-data safety

Never:
- Place live trades or orders.
- Change real exchange positions, leverage, margin, or balances.
- Initiate real payments, refunds, or subscription charges.
- Access or export customer secrets or unnecessary personal data.
- Disable authentication, authorization, risk controls, audit logs, or emergency-stop functionality.

Use synthetic test data for post-deployment smoke tests whenever possible. If a workflow would touch real money, live trading, or customer credentials, stop and request a separately scoped, safe procedure.

## 6. Failure and rollback

If deployment fails, health checks fail, unexpected errors appear, or the deployed artifact differs from the approved checksum:
- Stop further rollout immediately.
- Preserve logs and evidence with secrets redacted.
- Do not improvise repairs on production.
- Execute rollback only if rollback was explicitly included in the owner's authorization and the exact rollback target is known.
- Otherwise pause and request owner direction.

Never conceal partial deployment or report success based only on a command returning zero. Verify the actual running version and core health checks.

## 7. Release record

Create an append-only record at:

`Prompt/V1/REPORTS/11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT.md`

Record:
1. Exact owner authorization and scope.
2. Source commit, artifact checksum, and target environment.
3. Preflight checks and backup references.
4. Actions executed, timestamps, operator/tool, and exit codes.
5. Actual resulting version/state verified independently.
6. Health checks and smoke-test evidence.
7. Store submission/review/publication state where applicable.
8. Deviations, incidents, rollback details, and remaining risks.

Redact all credentials, tokens, private keys, and sensitive user information.

## 8. Stop condition

After the authorized action and verification, stop. Do not expand the rollout, change another environment, submit to another store, or perform unrelated production maintenance without new explicit authorization. Report the exact confirmed state and wait for the owner's next decision.
