# V1-10 — Final Build and Platform Packaging

## 1. Purpose

Produce reproducible, verifiable candidate build artifacts for the approved IBO-TS React migration across Android WebView/APK, PWA, and browser targets. A successful compile is not proof of a release-ready application. This prompt does not authorize publishing, store submission, production deployment, or public release.

## 2. Entry gate

Proceed only after:
- V1-08 coverage/parity report is explicitly approved.
- V1-09 non-functional verification report is explicitly approved, or every accepted exception is documented by the owner.
- V1-06 readiness findings relevant to packaging are resolved or explicitly accepted.
- The owner explicitly authorizes V1-10 and identifies the target platforms and artifact scope.

If any gate or required approval is missing, stop and report it.

## 3. Build integrity and reproducibility

Record before building:
- Repository, branch, exact commit SHA, and clean/dirty worktree status.
- Operating system and architecture.
- Node/runtime, package manager, Java/Gradle/Android SDK, and other relevant tool versions.
- Lockfile identity and dependency installation method.
- Exact build commands, environment variable NAMES (never values), build mode, and configuration files.
- Any generated files or local modifications.

Use the repository's existing documented build system. Do not invent commands, silently regenerate lockfiles, change dependency versions, or install unrelated tools. If a required tool or configuration is missing, report the blocker rather than improvising a production configuration.

Build from the approved commit in a controlled workspace. Do not include secrets or real user data in artifacts.

## 4. Android WebView/APK packaging

Verify and record:
- Application ID/package name and approved version name/code.
- WebView entry point, asset loading, HTTPS/origin assumptions, and offline behavior.
- System back behavior, navigation, deep links, keyboard, safe areas, orientation, and external-link handling.
- Required permissions and native bridges, including their intended purpose and allowed origins.
- Signing configuration presence without exposing keystore files, passwords, or private keys.
- Debug versus release build distinction.
- APK/AAB output path, file size, SHA-256 checksum, and build exit code, only when actually produced.

Do not create or change signing keys, application IDs, package ownership, store credentials, or signing configuration without explicit owner authorization. Never upload the package to a store in this phase.

Install and smoke-test the produced artifact only in an isolated test device/emulator approved for this task. Record device and WebView versions, launch result, core navigation, and any failure. A build that compiles but cannot launch or complete essential smoke tests is not a verified package.

## 5. PWA packaging

Verify:
- Web app manifest fields and icon references.
- Service-worker registration, cache versioning, update lifecycle, and stale-cache recovery.
- Installability requirements for the approved browsers.
- Offline fallback and behavior when APIs are unavailable.
- Deep-link navigation and refresh behavior.
- HTTPS and origin requirements.
- Asset paths and cache invalidation for the exact build.

Do not claim offline trading, payment, or exchange operations. Offline UI behavior must not imply that unavailable server-side actions succeeded.

## 6. Browser build

Verify:
- Production-mode build output and asset paths.
- Direct route entry, refresh, browser history, and unknown routes.
- Responsive behavior across the approved viewport matrix.
- No development-only banners, debug endpoints, or accidental local URLs.
- Correct RTL/LTR and English-digit behavior.

Do not publish the browser build or change DNS, hosting, CDN, or production configuration.

## 7. Artifact verification

For every artifact actually generated, record:
- Platform and artifact type.
- Exact path and filename.
- Byte size.
- SHA-256 checksum computed from the actual file.
- Build command and exit code.
- Install/launch/smoke-test evidence.
- Known limitations and whether it is debug or release-signed.

Never invent an artifact, checksum, path, build result, signing state, or successful test. If an artifact cannot be generated or validated, mark it BLOCKED or FAILED and explain why.

## 8. Deliverable

Create an append-only report at:

`Prompt/V1/REPORTS/10_FINAL_BUILD_AND_PLATFORM_PACKAGING.md`

Include:
1. Entry-gate approval references.
2. Exact source commit and environment.
3. Reproducible commands and outcomes.
4. Android, PWA, and browser packaging results separately.
5. Artifact inventory with verified checksums.
6. Install/launch/smoke-test evidence.
7. Deviations, blockers, and limitations.
8. A clear statement that no store upload, public release, or deployment occurred.

## 9. Stop condition

Stop after candidate artifacts and report are verified. Do not upload, submit to Cafe Bazaar/Myket/Google Play, merge to the default branch, deploy to VPS/production, alter DNS, or announce a release. Those actions require a separate explicit authorization under V1-11.
