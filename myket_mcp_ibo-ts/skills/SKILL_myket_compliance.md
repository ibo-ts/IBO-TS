---
name: myket-compliance
description: Deep compliance audit of Android and Backend components of IBO-TS against Myket Developer Platform regulations.
---

# Myket Compliance Verification Skill

## Purpose
Executes a multi-layer verification suite against:
1. `android/app/src/main/AndroidManifest.xml` (Permissions, Queries, Security flags).
2. `android/app/build.gradle` (targetSdk >= 34, minSdk 24, ProGuard, v1/v2/v3 signing).
3. `android/app/src/main/java/com/ibots/trading/MyketBilling.java` (AIDL, response code bundling).
4. `android/app/src/main/res/values-fa/strings.xml` (Financial risk disclaimers).
5. `backend/api/routes/subscription_routes.py` (Server-side purchase token verification & consume endpoints).

## Execution Steps
1. Call tool `myket_audit_android` via MCP.
2. Inspect the returned `compliance_score` (Target: 100).
3. If score < 100, analyze `issues` list and invoke `myket_auto_remediate`.
4. Re-run audit to verify that overall status is `PASS`.

