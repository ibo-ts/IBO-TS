# Myket MCP Server for IBO-TS (`myket_mcp_ibo-ts`)

Specialized Model Context Protocol (MCP) server engineered for **IBO-TS** to enforce **100% strict compliance** with all Myket developer policies, reviewer requirements, notification bell audits, and automated code remediation.

## Quick Links
- **[Full Technical Datasheet & Brochure](datasheet/CATALOG.md)**
- **[Developer Rules & Regulations](rules/myket_developer_rules.md)**
- **[DeepGraph Platform Manifest](deepgraph/manifest.json)**

---

## 1. Quick Start: Generate Orchestrator API Key
Run the auto-revocation key generator:

```bash
# Linux / Bash
bash api_for_ai_creator.sh

# Windows (PowerShell)
.\api_for_ai_creator.ps1

# Direct Python
python api_for_ai_creator.py
```
> **Security Guarantee:** Running this generator will automatically revoke and destroy any previous active key, issuing a single freshly minted key for external AI orchestrators.

---

## 2. Directory Structure

```
myket_mcp_ibo-ts/
├── server.py                  # Primary MCP JSON-RPC 2.0 stdio server
├── config.py                  # Central configuration & path resolver
├── api_for_ai_creator.py      # AI token minting & auto-revocation engine
├── api_for_ai_creator.sh      # Bash launcher
├── api_for_ai_creator.ps1     # PowerShell launcher
├── agents/                    # Master & Sub-Agents
│   ├── myket_master_agent.py
│   ├── notification_watcher_subagent.py
│   ├── compliance_officer_subagent.py
│   ├── remediation_patcher_subagent.py
│   └── publishing_pipeline_subagent.py
├── tools/                     # Operational tools
│   ├── code_auditor.py        # Code compliance scanner
│   ├── code_remediator.py     # Surgical patch engine
│   ├── web_scraper.py         # Notification bell & rules scraper
│   └── api_client.py          # Myket X-Access-Token REST client
├── skills/                    # Modular agent skills (compliance, remediation, release)
├── rules/                     # Comprehensive store guidelines & policy standards
├── hooks/                     # Pre-build & post-notification hooks
├── tasks/                     # Recurring notification polling & audit tasks
├── events/                    # Internal pub/sub event bus
├── deepgraph/                 # DeepGraph platform registry & GitHub repo tools
└── datasheet/                 # Datasheet, catalog & brochures
```

---

## 3. Running MCP Standalone or With AI Managers
```bash
python server.py
```
Or attach to Antigravity, Claude Code, Cursor, or DeepGraph using the configuration snippet provided in [CATALOG.md](datasheet/CATALOG.md).

