# IBO-TS — Prompt 12 Maintenance Backlog

- **Document ID:** `12_MAINTENANCE_BACKLOG`
- **Creation Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/12_POST_RELEASE_MONITORING_AND_MAINTENANCE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/12_POST_RELEASE_MONITORING_AND_MAINTENANCE.md)
- **Status:** `ACTIVE_BACKLOG`

---

## 1. Approved Maintenance & Enhancement Items

| Item ID | Category | Description | Target Phase | Risk Level |
|---|---|---|---|---|
| `MNT-001` | Build Optimization | Configure Rollup `manualChunks` in `vite.config.ts` to code-split Chart.js and Heroicons vendor chunks below 500 KB threshold. | Next Minor Release | Low |
| `MNT-002` | CI / CD Automation | Set up GitHub Actions workflow with Android SDK and Gradle to compile native release APK (`./gradlew assembleRelease`) in remote CI. | CI Pipeline Setup | Low |
| `MNT-003` | Performance Telemetry | Integrate lightweight Sentry browser error tracking SDK (with user privacy sanitization and secret filtering). | Post-Release | Low |
| `MNT-004` | Testing Expansion | Add Playwright / Puppeteer visual regression automated smoke tests across responsive viewports (320px, 375px, 768px, 1280px). | Next QA Cycle | Low |

---

## 2. Dependency Audit Schedule

- **Cadence:** Bi-weekly dependency review of `npm` and `pip` lockfiles.
- **Rule:** No dependency upgrades directly on production; all updates must pass isolated Vitest and Pytest regression suites.
