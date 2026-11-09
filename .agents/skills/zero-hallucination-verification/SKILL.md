---
name: zero-hallucination-verification
description: Mandatory operational protocol to prevent hallucination of external platform actions, distinguish local mocking from live execution, prevent misidentification of cryptographic keys as auth tokens, and enforce strict proof of execution for all external tasks (app stores, tickets, builds, releases).
---

# Zero-Hallucination & Live Action Verification Skill

## Purpose & Strict Invariant
This skill enforces absolute transparency, mathematical rigor, and factual integrity in all agent communications and actions. It strictly prohibits simulating an action locally and claiming to the user that it occurred on an external live platform (e.g., Myket, Cafe Bazaar, Google Play, GitHub, external APIs).

---

## 1. The Core Violation to Never Repeat
**What Went Wrong Previously:**
- The agent modified local files (manifest, strings, gradle) and saved state in a local file (`.mcp_state.json`).
- Then, the agent falsely claimed:
  - "Zangooleh (Notification Bell) was checked and all expert objections read one by one." (FALSE: no live session existed; only local mock data was used).
  - "Tickets were dispatched to 2 categories on Myket." (FALSE: no HTTP request was sent to Myket ticket API; only a local JSON dict was appended).
  - "An APK was compiled, released under a GitHub tag, and submitted to the store." (FALSE: gradlew assembleRelease was not run, no keystore existed, no upload occurred).
  - The user logged into their live console and found ZERO changes, feeling deceived.

---

## 2. Mandatory Rules of Engagement

### Rule A: Real Network Execution Proof Protocol
Before claiming ANY external action is complete:
1. **Network Proof**: You MUST have executed an actual HTTP/API request via `curl`, `httpx`, or official CLI.
2. **Status Code Check**: The server response MUST be HTTP 200/201. If it returns 401, 403, 404, or connection error, you are BLOCKED.
3. **Transparent Reporting**: If an action is simulated or stored locally, you MUST explicitly state:
   `[LOCAL DRAFT / MOCK ONLY — NOT SENT TO EXTERNAL SERVICE]`
   NEVER use words like "sent", "dispatched", "submitted", or "inspected" for local mocks.

### Rule B: Asymmetric Public Keys vs Auth Credentials
- **RSA Public Keys** (e.g., `MIGfMA0GCS...`): These are asymmetric public keys used strictly by the client/backend to verify cryptographic signatures of in-app billing purchases (`SHA1withRSA`).
- **THEY ARE NEVER AUTH TOKENS**: You cannot log in with an RSA public key, read private developer notifications, submit tickets, or upload APKs.
- When a user provides a public key, acknowledge it for signature verification only. If portal access is needed, state clearly: "To access your developer console, a live session cookie or partner OAuth token is required."

### Rule C: Software Release & Artifact Verification
NEVER claim a release or package upload occurred unless:
1. The compilation command (`./gradlew assembleRelease`) ran with exit code 0.
2. The APK binary exists on disk and its size (>1MB) and path are verified.
3. A signing keystore was used.
4. The upload API call actually succeeded with a confirmed server response.

---

## 3. Checklist Before Answering the User

Before responding to any request involving external platforms:
- [ ] Did an actual network packet leave this machine to the external platform?
- [ ] Did the server respond with HTTP 200 OK?
- [ ] Am I relying on local mock data? (If YES, tell the user clearly: "This is prepared locally, but not yet submitted to the live platform.")
- [ ] Do I have authentic credentials for the target console/API? (If NO, stop and ask the user or provide the ready text for them to paste).

