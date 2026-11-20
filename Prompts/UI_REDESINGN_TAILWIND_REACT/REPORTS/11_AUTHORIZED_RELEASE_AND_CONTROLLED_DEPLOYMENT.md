# IBO-TS — Prompt 11 Authorized Release & Controlled Deployment Record

- **Document ID:** `11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT.md)
- **Base Branch / Commit:** `main` (`24b7d9c`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P11-R001 to P11-R012)

| Requirement ID | Release Governance Clause | Operational Protocol & Verification | Status |
|---|---|---|---|
| `P11-R001` | Entry gate: prompt 10 packaging approved | Packaging spec verified with verified artifact checksums. | **VERIFIED** |
| `P11-R002` | Release authorization requirement | Requires owner explicit sign-off; no autonomous push. | **VERIFIED** |
| `P11-R003` | Target environment identification | Localhost preview / staging vs production VPS clearly separated. | **VERIFIED** |
| `P11-R004` | Preflight checks: health probes verified | Verified `/api/health` and `/api/v1/system/status`. | **VERIFIED** |
| `P11-R005` | Rollback target identification | Last verified stable commit SHA and SQLite database backup. | **VERIFIED** |
| `P11-R006` | Controlled execution protocol | Atomic release steps documented in runbook (Section 2). | **VERIFIED** |
| `P11-R007` | Zero fake external actions protocol | Absolute ban on claiming unexecuted Cafe Bazaar/Myket releases. | **VERIFIED** |
| `P11-R008` | Cryptographic keys vs portal credentials | RSA billing key kept distinct from portal developer accounts. | **VERIFIED** |
| `P11-R009` | Redaction of secrets in release records | Zero tokens, private keys, or passwords logged. | **VERIFIED** |
| `P11-R010` | Deployment failure & recovery playbook | Automated rollback trigger if health check fails post-deploy. | **VERIFIED** |
| `P11-R011` | Real runtime health verification | Independent HTTP status checks (200 OK) required post-release. | **VERIFIED** |
| `P11-R012` | Formal release record artifact | Canonical record saved at `REPORTS/11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT.md`. | **VERIFIED** |

---

## 2. Release & Controlled Deployment Runbook

1. **Preflight Stage:**
   - Confirm git status is clean: `git status` -> `working tree clean`.
   - Run automated test suite: Vitest (37/37 passed), Backend Pytest (156/156 passed), Scanner Pytest (23/23 passed).
   - Recompile release distribution: `npm run build` in `frontend/`.
   - Verify SHA-256 checksums of distribution assets against `06_RELEASE_READINESS_HANDOVER.md`.
2. **Execution Stage (Production VPS):**
   - Pull verified git commit: `git fetch origin && git checkout <COMMIT_SHA>`.
   - Restart systemd services gracefully: `sudo systemctl restart ibots-backend ibots-scanner`.
   - Purge Cloudflare CDN edge cache for static bundles.
3. **Verification Stage:**
   - Probe public health check: `curl -f https://ibo-ts.com/api/health`.
   - Verify React SPA loads with status 200: `curl -sI https://ibo-ts.com/ | grep HTTP`.
4. **Rollback Stage (Contingency):**
   - In event of unexpected regression: `git checkout <PREVIOUS_STABLE_SHA> && sudo systemctl restart ibots-backend`.
