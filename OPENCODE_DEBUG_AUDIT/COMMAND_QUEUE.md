# Command Queue

Queue status values: `PENDING`, `IN_PROGRESS`, `BLOCKED_OWNER`, `BLOCKED_ACCESS`, `FAILED`, `DONE`.

## Queue rules
- Process one item per dispatch, in priority order.
- Do not mark a task DONE without a result report and test evidence.
- Never repeat DONE items unless a new task ID explicitly requests regression verification.
- If blocked, record the exact missing permission/input and stop.
- Add new tasks at the bottom with a unique ID.

## Initial tasks

| ID | Priority | Status | Task | Required output |
|---|---|---|---|---|
| AUD-001 | P0 | PENDING | Build complete tracked-file inventory at baseline; classify every path and establish coverage tracking. | `REPORTS/FILE_COVERAGE.md` |
| AUD-002 | P1 | PENDING | Audit frontend build, Vite output, `sync-dist.mjs`, Pages artifact paths and workflow triggers. | `REPORTS/AUD-002-RESULT.md` |
| AUD-003 | P1 | PENDING | Static review of setup/start/stop scripts and systemd/Nginx service configuration; no execution on production hosts. | `REPORTS/AUD-003-RESULT.md` |
| AUD-004 | P1 | PENDING | Review dependency manifests, lockfiles, Python/Node versions and CI install reproducibility. | `REPORTS/AUD-004-RESULT.md` |
| AUD-005 | P1 | PENDING | Review backend auth, authorization, API validation, exception handling and database boundaries using local tests only. | `REPORTS/AUD-005-RESULT.md` |
| AUD-006 | P1 | PENDING | Review frontend auth/session, routing, API handling, RTL/LTR, accessibility and PWA/service-worker behavior. | `REPORTS/AUD-006-RESULT.md` |
| AUD-007 | P2 | PENDING | Review Android WebView and release configuration without accessing signing secrets. | `REPORTS/AUD-007-RESULT.md` |
| AUD-008 | P0 | PENDING | Security review of tracked paths, GitHub Actions permissions, secret exposure patterns and logging; never reveal secret values. | `REPORTS/AUD-008-RESULT.md` |
| AUD-009 | P1 | PENDING | Review Cloudflare and Railway integration requirements and identify the minimum scoped MCP permissions needed. Start read-only. | `REPORTS/AUD-009-RESULT.md` |
| AUD-010 | P1 | PENDING | Consolidate findings, rank severity/confidence, prepare safe fix plan and owner approval list. | `REPORTS/FINAL_AUDIT_REPORT.md` |

**Protected scope:** trading strategy, scanner calculations, signal logic, market-analysis formulas and outputs are read-only and must not be modified.
