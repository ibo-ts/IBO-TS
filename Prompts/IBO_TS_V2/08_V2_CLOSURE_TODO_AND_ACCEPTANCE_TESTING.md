# PHASE 6 — V2 FINAL CLOSURE, COMPLETE PROMPT AUDIT, MANDATORY TODO CHECKLIST & EVIDENCE-BASED ACCEPTANCE

This is the final scope document for IBO-TS V2. Once the owner declares “V2 prompts are closed” (or equivalent wording), treat the V2 prompt directory as a frozen, complete specification set and perform the closeout procedure below.

## 1. V2 closure trigger and full-directory reading rule

When the owner declares a prompt version closed, do not rely on memory, filenames, summaries, or the last prompt alone.

For V2:
1. Enumerate every file and subdirectory under `Prompts/IBO_TS_V2/` from the first item through the last.
2. Read every text/document/configuration file completely, including README, master prompt, global rules, task queue, every phase prompt, checklists, and supporting instructions.
3. Do not skip a file because its name suggests it is only a dashboard, UI, helper, archive, test, legacy, or optional file.
4. For non-text/binary files, inspect format, metadata, embedded content where supported, references, runtime use, and dependencies. Never pretend binary content was read as ordinary text.
5. Record the exact inventory, file path, file type, size, revision/commit reference, and whether its content was fully inspectable.
6. Resolve conflicts by applying the strongest owner protection rules first. The absolute frozen trading-domain prohibition overrides any contradictory legacy prompt.
7. Derive one consolidated, ordered, deduplicated TODO checklist from the actual contents of every file. Do not omit a requirement because it appears in more than one document; merge duplicates while preserving all acceptance conditions.
8. Do not silently add work that is not in the closed prompt set. Flag contradictions, ambiguity, missing inputs, and unsafe requirements.

The V2 prompt set is considered specification-closed after the owner’s closure declaration. Do not silently expand it or rewrite its scope. A later request must be recorded as a separately identified amendment or a new version. The authoritative consolidated checklist is `09_V2_MASTER_TODO.md`; update its individual items only with execution evidence.

## 2. Mandatory master TODO list

Create one authoritative checklist for the entire V2 scope. It must:
- include every actionable requirement derived from every V2 file;
- have a unique ID for each item;
- name the exact expected outcome and affected subsystem;
- identify dependencies, risks, owner approvals, and protected boundaries;
- define objective acceptance criteria and exact tests;
- identify whether the item is inspection-only, implementation, configuration, test, or owner action;
- include evidence links, test logs/reports, and changed-file references;
- distinguish NOT_STARTED, IN_PROGRESS, BLOCKED, FAILED, and DONE;
- include a dedicated checkbox for every individual requirement and sub-requirement.

Never mark an item complete based on code presence, a prompt statement, a screenshot alone, an agent's unsupported assertion, or a successful build alone.

## 3. Required completion notation

Every TODO line must have an explicit checkbox and evidence-backed status. Use exactly these status conventions:

- `[ ] NOT_STARTED`
- `[~] IN_PROGRESS`
- `[!] BLOCKED`
- `[x] DONE — 100% — OK`
- `[x] FAILED — evidence attached`

Use `DONE — 100% — OK` only when every acceptance criterion and required test level for that item passes. If any test level is unavailable, unrun, flaky, or failed, do not mark the item 100% done. Record the limitation and leave it IN_PROGRESS, BLOCKED, or FAILED as appropriate.

For each item, record:
- execution date/time and timezone;
- responsible agent/role;
- implementation commit or artifact reference;
- test environment and test data type;
- exact commands/actions executed;
- result for each test level;
- evidence/report reference;
- reviewer/verification result.

## 4. Three mandatory test levels for every applicable item

Every implementation or behavior-bearing requirement must be tested at all three levels below, where technically applicable. A test that is irrelevant to a specific item must be marked N/A with a written technical reason and reviewer confirmation; do not silently omit it.

### Level A — STANDARD
Normal expected usage:
- valid inputs and ordinary user paths;
- normal supported devices/browsers;
- expected data volumes and ordinary concurrency;
- success, normal cancellation, and standard error handling.

### Level B — HARD 2X
Elevated load and adverse conditions:
- twice the agreed normal test load or volume where measurable;
- repeated operations and concurrency;
- slow network, intermittent connectivity, retry and timeout behavior;
- duplicate requests, stale sessions, and boundary values;
- resource monitoring and regression checks.

### Level C — EXTRA HARD
Robustness and failure-oriented verification:
- maximum safe test volume within the approved test environment;
- process restart during pending work;
- service interruption and recovery;
- malformed or incomplete test data;
- repeated retry/idempotency and race-condition checks;
- security and cross-user isolation tests where applicable;
- recovery/rollback verification;
- CPU, RAM, disk, latency and error-rate observations.

These levels are test rigor tiers, not permission to overload production, attack external services, expose real user data, or perform dangerous actions. Run them in isolated local/staging/sandbox environments with synthetic or anonymized test data. Define safe limits before testing.

## 5. Test accounts, robot entitlement and subscription testing

When a workflow cannot be meaningfully verified without an account:
- Antigravity may create a dedicated synthetic test account in a local, staging, or provider sandbox environment if the available tools and permissions support it.
- Use synthetic identity and test-only credentials. Never use a real customer's account or personal data.
- If necessary, grant the test account a test-only robot entitlement or subscription fixture so UI and authorization states can be verified.
- Use mocked payment outcomes, provider sandbox mode, or test subscription records. Do not spend real money, use a real payment card/wallet, trigger a real charge, or buy a live subscription without separate explicit owner approval.
- Robot entitlement testing must not start a live trading bot, submit real orders, or change protected bot/trading behavior. Verify only entitlement display, access-control boundaries, and sandbox/mock behavior.
- Do not change live subscription/payment records or production entitlements for testing.
- Clean up synthetic accounts and test fixtures after evidence has been retained, unless they are explicitly designated as persistent test fixtures.

The frozen trading-analysis domain remains completely off-limits even when using a test account. No test tier authorizes changes to scanner, strategies, signal generation, trading decisions, execution, risk controls, or emergency stop.

## 6. One consolidated text-editor request page

Whenever Antigravity needs information, a decision, credentials, external account setup, or approval from the owner, it must gather all currently known requirements into one consolidated, clearly organized text-editor document/page and present that single page to the owner.

The page must include:
- the exact task and why the input is needed;
- every missing value or decision, grouped by subsystem;
- safe instructions for where/how the owner can obtain the required value;
- whether the field is a secret or non-secret;
- the exact configuration destination and expected format, without exposing existing secret values;
- what Antigravity can continue doing without the input;
- the consequences of not providing it;
- any approval required and the exact action that approval would authorize.

Do not scatter multiple disconnected questions across chat messages when they can be consolidated. Do not ask the owner to paste secrets into chat or a source file. Prefer secure secret-management interfaces and least-privilege credentials. Never claim that the page is open or visible until the UI confirms it.

If the owner must perform an external action that the agent cannot perform, mark only the dependent checklist item BLOCKED and continue independent permitted work.

## 7. Execution ownership and continuous progress

Antigravity is responsible for performing all authorized inspection, implementation, testing, documentation, and cleanup itself. It must not merely provide manual terminal commands for work it can safely execute.

Proceed through the checklist in order and continue independent work without unnecessary pauses. Stop only the affected item when blocked by missing owner input, unavailable permissions, external provider setup, production approval, a protected-domain boundary, or a material safety/data-loss risk.

Do not infer approval from silence. Do not repeat a denied or cancelled approval request. Do not claim a task is complete before verifying the actual result.

## 8. Quality gate and final V2 acceptance

Before declaring V2 complete:
- every file in the closed V2 directory has been read and accounted for;
- every requirement has a TODO ID and acceptance criteria;
- every applicable item has passed STANDARD, HARD 2X, and EXTRA HARD tests;
- all N/A test levels have justified explanations;
- no unresolved critical/high-severity defect remains hidden;
- authentication, payment, subscription, account, admin, PWA, Android WebView, language, email, data storage and backup surfaces are regression-tested where affected;
- all test accounts and test data are accounted for;
- no secrets are exposed;
- no unapproved production, DNS, paid-provider, or destructive data action occurred;
- the full diff and final repository state are reviewed;
- the absolute frozen trading-domain prohibition is confirmed.

The final report must include:
1. full V2 file inventory and read status;
2. complete TODO checklist with every status and evidence reference;
3. test matrix for STANDARD / HARD 2X / EXTRA HARD;
4. all blocked, failed, skipped and N/A items with reasons;
5. test account/fixture creation and cleanup record (without credentials);
6. resource and before/after comparisons where measured;
7. changed files and commit references;
8. known limitations and rollback instructions;
9. explicit confirmation that no frozen trading-domain behavior was modified.

A V2 phase or the whole V2 program is not DONE merely because implementation appears finished. Completion requires evidence for every applicable acceptance gate.
