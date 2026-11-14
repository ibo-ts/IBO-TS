# Prompt execution tracker

This is the consolidated TODO/status list for prompt-driven work in this repository. Statuses are based on inspected files and executed tests, not on prompt text alone.

| Prompt / artifact | Scope | Current status | Evidence / next action |
|---|---|---|---|
| `Prompts/IBO_TS_MARKET_MEMORY_V1/00_PROJECT_ORCHESTRATOR.md` | queue governance | DONE | Queue and decision locks inspected; follow serial order. |
| `00_MASTER_EXECUTION_PROMPT.md` | Market Memory V1 | DONE | Phases 1–3 implemented; scanner tests and combined regression pass. |
| `01_PHASE_SNAPSHOT_CAPTURE.md` | snapshot capture | DONE | `scanner/market_memory/service.py`; focused tests pass. |
| `02_PHASE_OUTCOME_LINKING.md` | outcome linking | DONE | append-only outcome/unmatched records and reconciliation implemented/tested. |
| `03_PHASE_SIMILARITY_LEARNING.md` | similarity/shadow | DONE | deterministic similarity and shadow report implemented; disabled by default. |
| `04_MANAGED_AUTH_AND_SOCIAL_LOGIN_PROMPT.md` | Supabase identity boundary | DONE / follow-up | ES256 verifier, safe external identity model/migration, provisioning guard and auth bridge implemented; production enablement remains config-gated. |
| `05_CHARTS_INTEGRATION_PROMPT.md` | chart integration | PHASE 0 DONE; PHASE 2 REVIEW | Existing performance page already has Chart.js and real endpoint data. ZIP provenance is unresolved; do not copy it blindly. Any further renderer work must be isolated and data-backed. |
| `CHARTS_PHASE0_REPORT.md` | chart inventory/mapping | DONE | 21-renderer mapping and risks documented. |
| `AGENTS.md` | repository safety/operations | ACTIVE GATE | Continue to enforce no secrets, no fake external claims, and artifact verification. |
| `SEO-AEO-GEO Ultimate-3.3.0-v2/*` | optional SEO skill suite | NOT REQUESTED | No execution authorization or user SEO objective supplied; leave unchanged. |

## Immediate TODOs

1. JDK 17, Gradle 8.2, and Android SDK 34 are configured; `assembleDebug` passed and a release-mode **local draft** also passed with a temporary keystore. Replace it with the owner-supplied production keystore/passwords before any store release.
2. Restart scanner through the deployment’s process manager and verify live `/api/health` returns 200; do not kill an unowned PID blindly.
3. If chart Phase 2 is still desired, resolve ZIP licensing/provenance and implement only adapters backed by canonical performance fields; add fixture-based browser tests.
4. Before production enablement, set `SUPABASE_AUTH_ENABLED=true` only in deployment environment and verify an actual linked-user flow; never enable via committed defaults.

## Verified baseline

`backend/tests` + `scanner/tests`: **194 passed** on the latest combined run.
