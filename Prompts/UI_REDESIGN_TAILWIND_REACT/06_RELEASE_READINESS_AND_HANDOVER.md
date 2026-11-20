# 06 — Release Readiness and Handover

> **ACTIVATION GATE**
>
> Execute only after the owner has approved the migration and QA reports, all release-blocking defects are resolved and verified, and the owner explicitly authorizes a release-readiness review.
>
> This prompt performs a readiness assessment and prepares a handover. It does **not** authorize deployment, publishing, store submission, production configuration changes, DNS/CDN changes, or public release.

## 1. Goal

Prepare a factual, evidence-based release candidate handover for the IBO-TS frontend migration. Confirm what is ready, what remains unverified, and what requires a separate owner decision.

## 2. Release candidate identity

Record:
- Repository, branch, exact commit SHA, and tag if one exists.
- Build environment and verified runtime/tool versions.
- Build command and full result.
- Artifact names, formats, sizes, and cryptographic hashes when available.
- Dependency changes and security/license review evidence.
- Configuration requirements, with secret values redacted.
- Supported platforms and tested versions/devices.

Do not invent artifacts, hashes, environment details, or compatibility claims.

## 3. Release checklist

Verify:
- Owner approval for all included migration units.
- Approved design specification implemented and reviewed.
- All critical routes and journeys tested.
- Android WebView first-priority checks passed.
- PWA checks passed.
- Browser checks passed.
- RTL/LTR and English-digit requirements verified.
- No unresolved blocker or critical regression.
- No secrets committed or exposed.
- API/backend contracts unchanged unless separately approved.
- Existing features and user data behavior preserved.
- Rollback procedure documented and tested where safe.
- Logs and reports complete and append-only.

Any unverified item must remain explicitly unverified. Do not convert missing evidence into a pass.

## 4. Platform-specific handover

Provide separate readiness statements for:
1. Android APK/WebView.
2. PWA.
3. Browser.

Do not assume that a successful browser build proves APK readiness. Do not change Android signing, package identifiers, store metadata, or WebView bridge without separate approval.

## 5. Deployment and publication prohibition

Without a separate, explicit owner authorization for the exact target and action, do not:
- Deploy to VPS or production.
- Change DNS, Cloudflare, CDN, domains, SSL, firewall, or server configuration.
- Publish or distribute an APK.
- Submit to Cafe Bazaar, Myket, or another store.
- Change payment settings, production secrets, or live API credentials.
- Merge into protected main branch or delete migration branches.
- Trigger any public release workflow.

If the owner later requests deployment, prepare a separate deployment plan with target, risk, backup, rollback, downtime, and verification steps for approval before execution.

## 6. Final handover report

Create:
`Prompt/V1/REPORTS/06_RELEASE_READINESS_HANDOVER.md`

Include:
- Candidate identity and commit.
- Evidence-backed checklist.
- Platform readiness table.
- Open defects and accepted limitations.
- Artifacts and hashes, if actually generated.
- Rollback and recovery procedure.
- Required owner decisions.
- Explicit statement that no deployment or publication was performed.

Use status `READY_FOR_OWNER_REVIEW` only when justified. Stop after presenting the report. Await separate explicit approval for any deployment, merge, store submission, or publication.
