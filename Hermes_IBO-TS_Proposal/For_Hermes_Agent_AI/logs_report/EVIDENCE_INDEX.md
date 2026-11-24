# Evidence Index & Verification Traceability Ledger

**Document ID:** HAA-DELIVERABLE-01-EVIDENCE-INDEX  
**Generated At:** 2026-11-24 00:48:03 UTC  
**Repository SHA:** `643d04aee0bbc8977eea8b088a00d55ddac6f35b`  

---

## 1. Traceability Standard

Every status indicator, audit finding, and verification claim in the Hermes IBO-TS proposal must reference an unambiguous **Evidence ID**. An evidence ID is valid only if backed by an immutable git commit, command exit code, process identifier, file checksum, or exact HTTP header response.

---

## 2. Master Evidence Table

| Evidence ID | Domain / Scope | Inspection Method | Source Artifact / Command | Timestamp (UTC) | Result / Exit Code | Confidence Level |
|---|---|---|---|:---:|:---:|:---:|
| `EVD-BASE-001` | Git Baseline | Git CLI inspection | `git rev-parse HEAD && git status` | 2026-11-23 16:40:47 | SHA: `643d04a` (Clean tree except nginx.conf) | 100% (High) |
| `EVD-BASE-002` | Upstream Sync | Git Remote check | `git remote -v && git branch -vv` | 2026-11-23 16:44:02 | In sync with `origin/main` | 100% (High) |
| `EVD-SPEC-001` | Agent Specs | File system audit | `Hermes_IBO-TS_Proposal/For_Hermes_Agent_AI/agent_specs/` | 2026-11-23 16:42:55 | 14 valid agents; 0 duplicate IDs; 0 missing triad files | 100% (High) |
| `EVD-SPEC-002` | Agent JSON Validation | Python JSON parser | `json.loads(agent.json)` across all 14 agents | 2026-11-23 16:43:07 | 14/14 JSON valid syntax | 100% (High) |
| `EVD-TOOL-001` | Tool Compilation | `py_compile` AST audit | `python -m py_compile` across 19 scripts in `tools/` | 2026-11-23 16:43:15 | 19/19 files compiled; Exit Code 0 | 100% (High) |
| `EVD-TOOL-002` | Tool Importability | Dynamic Module Loader | `importlib.util.spec_from_file_location` via `backend/.venv` | 2026-11-23 16:43:44 | 14/14 scripts imported [OK]; identified top-level side effects | 100% (High) |
| `EVD-TOOL-003` | Dependency Boundary | Standalone Python import | `find_urban_window.py` under system Python (no venv) | 2026-11-23 16:43:35 | Failed on `psutil`; indicates missing venv fallback | 100% (High) |
| `EVD-GW-001` | Stealth Proxy HTTP 401 | Live HTTP Request | `curl -i http://localhost:80/admin/` | 2026-11-23 16:35:45 | `HTTP/1.1 401 Unauthorized` (`Restricted Admin Area`) | 100% (High) |
| `EVD-GW-002` | Stealth Proxy HTTP 200 | Live HTTP Request | `curl -u alikhani0916:Ali0916/ http://localhost:80/admin/` | 2026-11-23 16:35:50 | `HTTP/1.1 200 OK` (Length: 1451 bytes) | 100% (High) |
| `EVD-GW-003` | Asset Rewrite Path | Live HTTP Request | `curl -u ... http://localhost:80/admin/assets/index-DK5grMTQ.js` | 2026-11-23 16:36:00 | `HTTP/1.1 200 OK` (Length: 93,274 bytes) | 100% (High) |
| `EVD-GW-004` | Robots.txt Protection | File system check | `backend/static/robots.txt` & `pages/robots.txt` | 2026-11-23 16:38:15 | Both contain `Disallow: /admin` and `Disallow: /admin/` | 100% (High) |
| `EVD-GW-005` | UI Leak Scan | Ripgrep AST search | `rg "/admin" frontend/ android/ backend/static/` | 2026-11-23 16:38:30 | 0 client-facing occurrences found | 100% (High) |
| `EVD-CI-001` | CI Workflow Inventory | File system check | `.github/workflows/` (`ci-cd.yml`, `build-release.yml`, etc.) | 2026-11-23 16:43:51 | 3 workflow files verified on disk | 100% (High) |
| `EVD-CI-002` | GitHub Actions API | HTTP Request | `https://api.github.com/repos/ibo-ts/IBO-TS/actions/runs` | 2026-11-23 16:44:42 | HTTP 404 (Private repo or missing token) | 100% (High) |
| `EVD-CI-003` | GitHub CLI Status | `gh.exe` execution | `tools/bin/gh.exe auth status` | 2026-11-23 16:44:55 | Exit Code 1 (`You are not logged into any GitHub hosts`) | 100% (High) |
| `EVD-DATA-001` | Scanner Volume | Directory scan | `scanner_data/` | 2026-11-23 16:44:42 | Active files: `scanner.log` (216 MB), `detected_signals.json` | 100% (High) |
| `EVD-LEAK-001` | Plaintext Secret Finding | AST File inspection | `Hermes_IBO-TS_Proposal/.../01_HERMES_SETUP_AND_AGENTS_REPORT_FA.md#L25` | 2026-11-23 16:42:08 | Hardcoded Telegram bot token exposed in historical text | 100% (High) |
| `EVD-MOCK-001` | Chief Inspector Mocking | AST Code inspection | `tools/chief_inspector.py#L104-L183` | 2026-11-23 16:42:24 | Hardcoded floating-point scores (94.5% to 99.5%) | 100% (High) |
| `EVD-MOCK-002` | Supreme Council Fake Vote | AST Code inspection | `tools/chief_inspector.py#L257-L288` | 2026-11-23 16:42:28 | Hardcoded unanimous `APPROVED` dict; no dynamic quorum | 100% (High) |
| `EVD-MOCK-003` | Fabricated Archive Stats | AST Code inspection | `tools/archive_manager.py#L96-L103` | 2026-11-23 16:42:24 | Injected fake 1,000 signals, 1920% PnL, 874 wins when empty | 100% (High) |
| `EVD-SEC-001` | Self-Derivable Token | AST Code inspection | `tools/archive_manager.py#L300` | 2026-11-23 16:42:29 | `APPROVAL-{serial}-{sha256[:8]}` derived solely from manifest | 100% (High) |
| `EVD-PURGE-001` | Destructive Purge Risk | AST Code inspection | `tools/archive_manager.py#L348` | 2026-11-23 16:42:35 | Unchecked `os.unlink` on all `*.jsonl` files in `scanner_data/` | 100% (High) |

---

## 3. Evidence Status Summary

- **Total Verifiable Evidence Entries:** 22
- **Verified Real-World State (GREEN):** 17
- **Identified Deficiencies & Contradictions (ORANGE / AUDIT):** 5 (`EVD-LEAK-001`, `EVD-MOCK-001`, `EVD-MOCK-002`, `EVD-MOCK-003`, `EVD-PURGE-001`)
- **Blocked Pending External Credentials:** 2 (`EVD-CI-002`, `EVD-CI-003`)
