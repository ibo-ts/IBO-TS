# IBO-TS Baseline Repository & Operational State Report

**Document ID:** HAA-DELIVERABLE-01-BASELINE  
**Execution Timestamp:** 2026-11-24 00:48:03 UTC  
**Target Repository:** `ibo-ts/IBO-TS`  
**Active Working Directory:** `C:/Users/Administrator/Downloads/IBO-TS`  
**Git Working Branch:** `main`  
**Current HEAD Commit SHA:** `643d04aee0bbc8977eea8b088a00d55ddac6f35b`  
**Remote Upstream:** `origin` (`https://github.com/ibo-ts/IBO-TS.git`)  
**Working Tree State:** Tracked modification in `nginx/nginx.conf` (dual-domain reverse proxy and `/admin` stealth block alignment).  

---

## 1. Executive Summary & Audit Mandate

In accordance with **Prompt 01 (`01_REPOSITORY_BASELINE_AND_EVIDENCE_FA.md`)** and **Master Execution Protocol (`00_MASTER_EXECUTION_PROTOCOL_FA.md`)**, this document establishes the empirical, verifiable baseline of the `ibo-ts/IBO-TS` codebase prior to any architectural, tool, or registry refactoring.

All claims within this document are backed by reproducible file system hashes, process inspection exit codes, and AST syntax parsing. Historical assertions, installation summaries, and decorative metrics have been systematically re-audited and cross-checked against actual disk state.

---

## 2. Source Code & Configuration Tree Separation

The repository is partitioned into distinct functional planes:

| Functional Plane | Path | Primary Technologies | Operational Role |
|---|---|---|---|
| **Backend Core** | `/backend` | Python 3.12, FastAPI, SQLAlchemy, Alembic, Uvicorn | Trading API, Auth, Dual-Domain Email, Encrypted Vault |
| **Scanner Engine** | `/scanner` | Python 3.12, Flask, CCXT, Pandas, NumPy | Momentum Scanner (:5500), JSONL Trade Signals |
| **Static Frontend** | `/backend/static`, `/frontend` | Vanilla JS / React SPA, Vite, HTML5, CSS3 | Multi-exchange trading portal, PWA, Template system |
| **Android WebView** | `/android` | Java / Kotlin, Gradle, Android WebView | Native mobile client with dual billing (Bazaar, Myket) |
| **Edge & Proxy** | `/nginx` | Nginx 1.31.8 (Win/Linux), Cloudflare Tunnel | Reverse proxy, SSL termination, Stealth `/admin` gateway |
| **Hermes Multi-Agent** | `/Hermes_IBO-TS_Proposal` | Hermes Agent, JSON Schemas, Markdown Prompts | 14-Agent autonomous squad, Council protocols, Kanban |
| **Ops & Diagnostics** | `/tools` | Python, PowerShell, Bash | Verification scripts, Watchdogs, Nginx & VPN controllers |
| **CI / CD Pipelines** | `/.github/workflows` | GitHub Actions YAML | Automated testing, Release APK build, Cloudflare deploy |

---

## 3. Agent Registry & Specification Triad Verification

The Hermes multi-agent framework specifies 14 specialized agents in `Hermes_IBO-TS_Proposal/For_Hermes_Agent_AI/agent_specs/`. Each agent is required to adhere to the strict 3-file package standard (`agent.json`, `README.md`, `SYSTEM_PROMPT.txt`).

### Registry Audit Table:

| # | Agent ID | Unit / Division | Primary Mission | Triad Complete? | Tools Count | Dependencies |
|:---:|---|---|---|:---:|:---:|---|
| 1 | `orchestrator` | Executive Governance | Squad coordination, Task decomposition, Dispatch | YES (3/3) | 3 tools | planner, qa-lead |
| 2 | `strategic-planner` | Executive Governance | Strategic roadmapping, capacity planning | YES (3/3) | 2 tools | orchestrator |
| 3 | `qa-lead` | Quality & Safety | Code review, regression testing, quality gating | YES (3/3) | 3 tools | backend, scanner |
| 4 | `chief-inspector` | Quality & Safety | Independent audit, Zero-Hallucination validation | YES (3/3) | 4 tools | all squad agents |
| 5 | `security-auditor` | Security & Compliance | Secret leak prevention, least-privilege audit | YES (3/3) | 3 tools | devops, backend |
| 6 | `domain-isolation-auditor` | Security & Compliance | .com (EN/LTR) vs .ir (FA/RTL) strict isolation | YES (3/3) | 2 tools | frontend, backend |
| 7 | `backend-engineer` | Core Engineering | FastAPI endpoints, exchange adapters, unit tests | YES (3/3) | 4 tools | database-engineer |
| 8 | `database-engineer` | Core Engineering | SQLite schema, Alembic migrations, Vault security | YES (3/3) | 3 tools | backend-engineer |
| 9 | `scanner-engineer` | Core Engineering | Flask momentum scanner, JSONL streaming signals | YES (3/3) | 3 tools | backend-engineer |
| 10 | `frontend-engineer` | Core Engineering | SPA interface, Light Theme UI, cache-busting | YES (3/3) | 3 tools | backend-engineer |
| 11 | `quant-researcher` | Quantitative Research | Backtesting models, Sharpe/Sortino ratios | YES (3/3) | 3 tools | scanner-engineer |
| 12 | `devops-sre` | Infrastructure & SRE | Process uptime, systemd watchdogs, resource tuning | YES (3/3) | 4 tools | edge-release |
| 13 | `edge-release-manager` | Infrastructure & SRE | Cloudflare edge, APK builds, stealth proxying | YES (3/3) | 3 tools | devops, qa-lead |
| 14 | `archive-officer` | Infrastructure & SRE | 24h cold storage packaging, checksum manifest | YES (3/3) | 3 tools | orchestrator |

**Verification Outcome:**
- Total Agent Specifications Detected: **14** (plus `_templates` scaffold directory).
- Missing Triad Files: **0** (All 14 agents possess valid `agent.json`, `README.md`, and `SYSTEM_PROMPT.txt`).
- Malformed / Unparseable JSON: **0**.
- Duplicate Agent IDs: **0**.

---

## 4. Diagnostics & Operational Tools Static Audit

An automated compilation and import test was executed across all Python modules in `tools/`:

- **Syntax & Bytecode Compilation (`py_compile`):** 19 of 19 Python files compiled with Exit Code 0.
- **Module Import Verification (via `backend/.venv`):**
  - Clean Imports: `archive_manager`, `branding_assets_manager`, `build_email_showcase`, `check_nginx`, `chief_inspector`, `domain_isolation_scanner`, `edge_release_manager`, `find_urban_window`, `hermes_startup_checklist`, `manage_dependencies`, `merge_trade_histories`, `run_tests`, `ui_debugger`, `urban_vpn_controller`.
  - **Identified Deficiency (Side Effects):** Several operational tools (`build_email_showcase.py`, `check_nginx.py`, `urban_vpn_controller.py`, `find_urban_window.py`) execute side effects upon raw import rather than strictly encapsulating entrypoints within `if __name__ == "__main__":` blocks. This will be remediated in Prompt 02.
  - **Identified Deficiency (Virtual Environment Dependency):** `find_urban_window.py` requires `psutil`. When executed under system Python without `.venv`, import fails with `ModuleNotFoundError`. Tools must gracefully handle missing optional dependencies or verify runtime environment.

---

## 5. Reverse Proxy, Gateway & Stealth Security Audit

In alignment with user instructions, the Hermes web interface (`localhost:9119`) has been bridged through Nginx under a stealth administration route:

- **Public Route:** `https://ibo-ts.ir/admin/` (HTTP 301 from `/admin` to `/admin/`).
- **Authentication Scheme:** HTTP Basic Auth (`.htpasswd_admin`) utilizing SHA-1 password hashing.
  - User: `alikhani0916`
  - Pass: `Ali0916/`
- **Reverse Proxy Target:** `http://127.0.0.1:9119/`.
- **Header Injections:**
  - `Host: 127.0.0.1:9119` (Required: Hermes rejects non-matching Host headers).
  - `X-Forwarded-Host: $host`
  - `X-Forwarded-Prefix: /admin` (Triggers Hermes built-in asset path rewriting).
- **Stealth Protection:**
  - `backend/static/robots.txt`: Added `Disallow: /admin` and `Disallow: /admin/`.
  - `pages/robots.txt`: Added `Disallow: /admin` and `Disallow: /admin/`.
  - Public Client Verification: 0 links or traces in React SPA, PWA, Android WebView, or email templates.
- **Empirical HTTP Verification:**
  - `curl -I http://localhost:80/admin/` -> `HTTP/1.1 401 Unauthorized` (Realm: "Restricted Admin Area").
  - `curl -u alikhani0916:Ali0916/ http://localhost:80/admin/` -> `HTTP/1.1 200 OK` (Content-Length: 1451).
  - Static Asset Delivery (`/admin/assets/index-DK5grMTQ.js`) -> `HTTP/1.1 200 OK` (93,274 bytes).

---

## 6. CI/CD Workflows & Remote Status

The repository contains 3 GitHub Actions workflow definitions:
1. `.github/workflows/build-release.yml` (184 lines) — Android APK compilation, keystore signing, and GitHub release tagging.
2. `.github/workflows/ci-cd.yml` (137 lines) — Backend & scanner pytest execution, Docker build, linting.
3. `.github/workflows/deploy-cloudflare-pages.yml` (35 lines) — Static export deployment to Cloudflare Pages.

**Remote Execution Status:**
- Local Git Commit: `643d04aee0bbc8977eea8b088a00d55ddac6f35b`
- GitHub CLI Status: `gh.exe` detected in `tools/bin/gh.exe` but unauthenticated (`gh auth login` required).
- In accordance with Zero-Hallucination guidelines, live remote workflow run results are designated as: **BLOCKED / UNAUTHENTICATED (GH_TOKEN REQUIRED)**. No synthetic CI pass badges or fabricated runs are reported.

---

## 7. Storage, Logs & Large File Footprint

A full scan of repository storage (excluding `.git`) identified 198 files exceeding 500 KB. The top storage consumers are:
- `scanner_data/scanner.log`: 216.54 MB (Active rotating log)
- `archives/stage_ARC-20261123-124439-6D4F63/scanner_data/scanner.log`: 215.78 MB (Cold storage snapshot)
- `scanner_data/detected_signals.json`: 105.12 MB
- `archives/.../scanner_signals.jsonl`: 103.09 MB
- `scanner_data/live_trades.json`: 80.75 MB
- Binaries (`tools/bin/cloudflared.exe` 52.82 MB, `tools/bin/gh.exe` 39.85 MB).

**Data Integrity Policy:** Scanner JSONL and JSON signal files are mission-critical financial streaming data and must NEVER be deleted via blanket wildcards (`rm -rf *.jsonl`).

---

## 8. Operational Guardrails

This baseline firmly establishes that:
1. No production financial orders or transactions shall be executed.
2. No live exchange API keys shall be queried with non-paper endpoints.
3. All verification within this suite is strictly confined to sandbox, unit testing, AST linting, and local process management.
