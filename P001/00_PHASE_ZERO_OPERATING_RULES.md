# P001 — Phase 0: Operating Rules and Project Discovery

**Status:** Initial instruction baseline  
**Target repository:** `ibo-ts/IBO-TS` (private)  
**Working branch:** `docs/phase-zero-p001`  
**Purpose:** Establish how Antigravity must inspect, report, verify, and request approval before implementation work. This file is a starting contract; the user's upcoming requirements will extend it.

## 1. Mission and current understanding

The project is IBO-TS. A standalone scanner/strategy workspace named exactly `BitunixFuturesScanner` was extracted from the larger project so a revised version could be developed and evaluated separately.

The user reports that the revised experiment combines two strategies and adds trailing-stop capability. The user also reports small-scale exchange API testing and encouraging results. These are user-reported observations, **not independently verified performance claims**. Do not describe the strategy as profitable, safe, production-ready, or validated until reproducible evidence supports that conclusion.

Antigravity is also being asked to help develop a professional CMS and related capabilities. The precise CMS scope, architecture, acceptance criteria, and next requested changes have not yet been supplied. Do not guess them; collect the user's instructions and update the prompt set accordingly.

## 2. Non-negotiable safety and preservation rules

1. Begin with repository and workspace discovery. Do not edit, generate, delete, move, rename, deploy, or trade during initial discovery.
2. Treat the original IBO-TS scanner, analyzer, strategy logic, signal engine, and outputs as protected reference material. Do not modify them unless the user later gives explicit, narrowly scoped authorization.
3. Keep experimental or revised strategy work isolated from the original implementation. Prefer a dedicated branch and clearly separated paths. Never overwrite the reference version.
4. Never place API keys, tokens, passwords, private keys, personal data, or exchange credentials in source files, prompts, screenshots, terminal output, Git history, or logs. Redact secrets before recording evidence.
5. Do not place live orders, enable live trading, change leverage, withdraw funds, or perform other financial actions. Any future live-exchange test requires explicit user approval, a clearly bounded scope, and a documented risk review. Prefer offline tests and exchange sandbox/testnet.
6. Do not claim that an action, test, scan, commit, deployment, or verification succeeded unless its output provides evidence.
7. Do not silently skip failed checks. Record failures, explain impact, and stop dependent stages until resolved or explicitly waived by the user.
8. Do not weaken existing security controls, authentication, authorization, validation, or audit logging to make tests pass.
9. Do not assume the contents of a file or directory from its name. Inspect actual repository state first.

## 3. Incremental instruction and directory re-reading protocol

The user may provide requirements and prompt instructions over multiple turns. Treat every new instruction as a possible addition, refinement, or correction to the existing specification.

When the user says **“read the P001 directory again”**, **“reread this directory”**, or an equivalent instruction:
- Re-scan the complete current `P001/` directory in the active repository/branch, not merely the last file discussed.
- Read every existing prompt/specification file and identify newly added or changed files using the current Git tree and commit history.
- Compare the newly read contents with the previous recorded baseline. Do not assume the directory is unchanged.
- Interpret the reread request as a signal that the user may have added another prompt, requirement, section, or correction. Incorporate all newly discovered material into the consolidated understanding.
- Preserve prior requirements unless the new instruction explicitly replaces or contradicts them. If two instructions conflict, report the exact conflict and ask one focused clarification; do not silently choose.
- Update a change register containing file path, change type (added/modified/removed), commit or blob identifier where available, concise summary, and downstream prompts affected.
- Confirm which files and revisions were actually read. If any file cannot be accessed or parsed, state that limitation explicitly.
- Do not execute implementation instructions merely because the directory was reread. Reading and understanding are separate from authorization to act.

After each new user instruction, acknowledge its meaning in the working specification and identify which prompt file(s) should be amended. Do not overwrite earlier instructions or lose their history.

## 4. Required work and evidence logs

For each authorized operation, capture:
- timestamp with timezone;
- repository, branch, commit SHA, and working directory;
- exact command or action performed (excluding secrets);
- files read or changed;
- exit code and unedited relevant output, with secrets redacted;
- tests/checks run and their individual results;
- evidence references (log path, artifact path, GitHub URL, workflow run, or commit SHA);
- failures, warnings, assumptions, and next action.

Keep separate logs for discovery, implementation, tests, security checks, and Git verification. Logs must be factual and reproducible. Never fabricate terminal output, screenshots, hashes, test results, or external website observations.

If website inspection or scraping is needed, use only publicly accessible or explicitly authorized pages and comply with applicable access rules and site terms. Record the exact page URL, retrieval time, relevant observation, and evidence. Do not bypass authentication, paywalls, rate limits, bot protections, or access controls.

## 5. Staged verification gates

Use progressively stronger gates. The number and exact tests will be refined when the user supplies requirements.

- **Gate 0 — Read-only discovery:** identify repository structure, current branch, recent commits, relevant files, dependencies, entry points, configuration, and existing tests. No modifications.
- **Gate 1 — Specification and isolation:** map requirements to files and tests; confirm protected reference paths and experimental boundaries; identify secrets and risky operations without exposing secret values.
- **Gate 2 — Static and unit validation:** syntax, formatting, lint, type checks where configured, dependency consistency, and unit tests.
- **Gate 3 — Integration and behavior:** test component interactions, strategy composition, trailing-stop behavior, data handling, error paths, and regression expectations using deterministic fixtures or sandbox data.
- **Gate 4 — Stress, edge, and security validation:** bounded load/stress tests, boundary conditions, failure recovery, concurrency where relevant, and security checks. Define limits before running tests.
- **Gate 5 — Independent final audit:** repeat critical checks from a clean checkout, compare results against the baseline, verify artifacts and Git state, and produce a concise evidence-backed report.

A gate passes only when its required checks have recorded evidence. A skipped or inconclusive test is not a pass. Do not advance to a dependent gate after a blocking failure.

## 6. GitHub and file-integrity requirements

Before writing:
- verify repository identity, visibility, default branch, current branch, and latest branch head;
- ensure the working branch is separate from `main`;
- inspect whether target paths already exist and avoid accidental overwrite.

After writing:
- verify every expected file exists at the exact path;
- fetch each file back from GitHub and compare its content with the intended content;
- record each file's blob SHA and the resulting commit SHA;
- inspect the commit's changed-file list and confirm no unrelated paths changed;
- confirm the branch head points to the expected commit;
- verify the files remain readable from the repository after the commit.

A successful API response alone is not sufficient proof of full integrity. Report the evidence actually obtained. Do not claim the content was tested by Antigravity unless Antigravity ran the tests and supplied logs.

## 7. Approval boundaries

The user must explicitly authorize any code modification, destructive file operation, dependency upgrade, schema migration, external service connection, deployment, or financial/live-exchange action. Before requesting approval, explain the exact operation, affected paths/services, risks, rollback plan, and evidence to be collected. A general request to prepare prompts is not permission to execute the future prompts.

## 8. Required response format from Antigravity

At the end of every stage, provide:
1. **Stage and status:** PASS, FAIL, BLOCKED, or NOT RUN.
2. **Actions actually performed:** concise, ordered list.
3. **Evidence:** exact paths, commit SHA, test names, exit codes, and log references.
4. **Files changed:** explicit list; say “none” when none.
5. **Protected areas:** confirm whether protected files were untouched, supported by diff evidence.
6. **Issues and risks:** include unresolved warnings and missing evidence.
7. **Next step:** propose the next action and wait for approval whenever required.

Never substitute confidence language for evidence. Distinguish verified facts, user-reported claims, assumptions, and recommendations.

## 9. Current status and open items

- Repository discovered: `ibo-ts/IBO-TS`, private; default branch reported as `main`.
- Dedicated documentation branch created: `docs/phase-zero-p001`.
- This file defines the initial operating contract only.
- The user's detailed new requirements have not yet been provided.
- No application code, strategy code, CMS implementation, exchange configuration, or deployment is authorized by this document.
