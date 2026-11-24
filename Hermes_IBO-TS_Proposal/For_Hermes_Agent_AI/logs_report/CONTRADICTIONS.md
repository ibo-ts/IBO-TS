# Reconciliation of Historical Claims vs. Empirical Code State

**Document ID:** HAA-DELIVERABLE-01-CONTRADICTIONS  
**Audit Date:** 2026-11-24 00:48:03 UTC  
**Governing Standard:** Prompt 01 (`01_REPOSITORY_BASELINE_AND_EVIDENCE_FA.md`), Zero-Hallucination Protocol  

---

## 1. Purpose & Methodology

A rigorous multi-agent engineering architecture cannot be built upon unverified assumptions or legacy claims. Historical documentation often preserves aspirational goals, placeholder mocks, or decorative reports that contradict the actual executable state of the repository.

This document systematically contrasts every major assertion found in historical reports (notably `01_HERMES_SETUP_AND_AGENTS_REPORT_FA.md`) and operational tools against the live codebase, identifying exact contradictions, root causes, severity ratings, and actionable remediation plans.

---

## 2. Contradiction Matrix

| ID | Topic / Historical Claim | Claimed State | Empirical Reality | Evidence ID | Severity | Remediation Mandate |
|---|---|---|---|:---:|:---:|---|
| **CTR-01** | **Telegram Bot Secret Hygiene** | "Security guaranteed via numeric user ID lock." | Plaintext bot token (`9141583293:AAG3...`) was committed directly into historical markdown report (`01_HERMES_SETUP_AND_AGENTS_REPORT_FA.md#L25`). | `EVD-LEAK-001` | **CRITICAL** | Immediately redact token from documentation; advise Project Owner to rotate bot token on Telegram @BotFather; ensure secret scanning hooks block future token commits. |
| **CTR-02** | **Squad Size & Registry Count** | "Six specialized profiles deployed according to 3-tier standard." | Repository defines **14** specialized agent directories in `agent_specs/`. The historical report omitted 8 critical agents (`strategic-planner`, `chief-inspector`, `domain-isolation-auditor`, `edge-release-manager`, `frontend-engineer`, `quant-researcher`, `devops-sre`, `archive-officer`). | `EVD-SPEC-001` | **HIGH** | Reconcile machine-readable registry to encompass all 14 agents; update organizational taxonomy documentation. |
| **CTR-03** | **Chief Inspector Benchmark Scoring** | "Rigidly audits and scores all specialized agents from 0% to 100% based on verified tests and code health." | Benchmark scores for 10 of 12 agents in `tools/chief_inspector.py` are hardcoded static floating-point numbers (e.g. `edge_score = 98.0`, `scanner_score = 97.0`, `planner_score = 99.0`). Only `database-engineer` performs a PRAGMA integrity check. | `EVD-MOCK-001` | **HIGH** | Prompt 02: Replace hardcoded constants with dynamic metrics derived from test suite results, syntax validation, and process watchdog telemetry. |
| **CTR-04** | **Supreme Council Voting Deliberation** | "Executes a 4-Member Supreme Council voting protocol for global online releases." | Council voting function (`deliberate_supreme_council()`) returns a hardcoded dictionary where all 4 members vote `APPROVED` with static Persian strings, and `quorum_met: True`. No dynamic debate, no independent evidence validation, no dissent mechanism. | `EVD-MOCK-002` | **HIGH** | Prompt 02: Implement independent vote casting where missing evidence yields `NO_VOTE`, quorum requires actual threshold calculation, and failures block releases. |
| **CTR-05** | **Archive Performance Metrics & Signals** | "Accurate cumulative PnL% and signal performance summary for UI." | When `scanner_data/*.jsonl` is empty or unpopulated, `aggregate_signals()` in `tools/archive_manager.py` injects fabricated numbers: 1,000 signals, 1920% PnL, 874 wins, 126 losses (87.4% win rate). | `EVD-MOCK-003` | **CRITICAL** | Zero-hallucination mandate: Empty files MUST result in 0 signals and `NO_DATA` status, never synthetic profit figures. |
| **CTR-06** | **Scanner Signal File Deletion (Purge)** | "Safe 2-phase purge of processed logs and cache." | `execute_approved_purge()` executes `os.unlink()` on ALL `*.jsonl` files in `scanner_data/`. This permanently deletes raw trade streaming signals, violating data retention and risking scanner desynchronization. | `EVD-PURGE-001` | **HIGH** | Purge must default to Dry-Run, protect `scanner_data/*.jsonl` signals from blanket wildcards, and require an explicit human confirmation token. |
| **CTR-07** | **Manager Approval Token Mechanism** | "Requires manager approval token for purge security." | The approval token is calculated as `APPROVAL-{serial}-{sha256[:8]}`, which is derived entirely from the public manifest itself. Anyone with read access can trivially generate the token without actual orchestrator authorization. | `EVD-SEC-001` | **MEDIUM** | Prompt 02 & Prompt 08: Replace self-derivable token with an independent cryptographic token generated and stored outside the public archive manifest. |
| **CTR-08** | **Swarm Dispatcher Operational Readiness** | "Automatic dispatcher immediately identified task t_24ba715e in running state, proving 100% swarm operation." | No continuous background daemon or autonomous process dispatcher is active. The Kanban task status was recorded as a static test artifact rather than a running autonomous multi-agent scheduler loop. | `EVD-BASE-001` | **MEDIUM** | Clearly distinguish between static task specifications and live daemonized dispatch execution (Prompt 05 & Prompt 06). |

---

## 3. Remediation Roadmap Alignment

All identified contradictions are directly assigned to subsequent prompts in this suite:
- **Prompt 02 (`02_AUDIT_AND_REPAIR_UNTRUSTED_TOOLS_FA.md`)**: Remediates `CTR-03`, `CTR-04`, `CTR-05`, `CTR-06`, `CTR-07`.
- **Prompt 03 (`03_AGENT_REGISTRY_AND_PACKAGE_RECONCILIATION_FA.md`)**: Remediates `CTR-02`.
- **Prompt 05 & 06 (`ORCHESTRATOR` & `KANBAN`)**: Remediates `CTR-08`.
- **Prompt 08 (`SECURITY & SECRETS`)**: Remediates `CTR-01`.
