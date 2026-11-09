# IBO-TS MYKET MCP SERVER — TECHNICAL DATASHEET & ORCHESTRATION CATALOG
================================================================================
**Release Version:** 1.0.0-PROD  
**Node ID:** `mcp-node-myket-ibo-ts`  
**Platform Architecture:** DeepGraph Modular Repo-to-MCP Mesh  
**Target Application:** IBO-TS Android Trading & Scanner Platform (`com.ibots.trading`)  
**Security Governance:** Auto-Revoking Vault Authentication (`api_for_ai_creator.sh`)  

---

## 1. Executive Summary & Purpose
`myket_mcp_ibo-ts` is an autonomous Model Context Protocol (MCP) server engineered specifically for **IBO-TS**. It ensures **100% strict compliance** with every Myket app store policy, developer regulation, and reviewer benchmark. 

### Core Operational Pillars:
1. **Header Notification Bell Auditor:** Scrapes, ingests, and analyzes developer notifications, expert rejection remarks, and support tickets from `developer.myket.ir`.
2. **Autonomous Defect Remediation:** Pinpoints reviewer objections to exact source files in `android/` and `backend/`, applying surgical, standard-compliant code/configuration fixes.
3. **Official Myket REST & Partner API Automation:** Supports `X-Access-Token` full-allow operations for In-App Billing verification, SKU catalog synchronization, purchase consumption, and release tracking.
4. **DeepGraph & AI Orchestrator Gateway:** Allows seamless control from any AI CLI manager (Antigravity, Claude Code, Cursor, Codex, DeepGraph) via a single cryptographically auto-revoking API key.

---

## 2. System Architecture & Topology

```
+-----------------------------------------------------------------------------------+
|                        ANY AI CLI MANAGER / ORCHESTRATOR                          |
|             (Google Antigravity | Claude Code | Cursor | DeepGraph | Codex)           |
+-----------------------------------------------------------------------------------+
                                          |
                         [Active AI Token: MYKET_MCP_AI_...]
                                          v
+-----------------------------------------------------------------------------------+
|                   myket_mcp_ibo-ts (MCP JSON-RPC 2.0 Server)                      |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  |                            MYKET MASTER AGENT                               |  |
|  +-----------------------------------------------------------------------------+  |
|       |                     |                         |                  |        |
|       v                     v                         v                  v        |
|  [Notification      [Compliance Officer]      [Remediation      [Publishing       |
|    Watcher]         - AndroidManifest.xml       Patcher]          Pipeline]       |
|  - Bell Alerts      - build.gradle            - Surgical XML    - X-Access-Token  |
|  - Expert Defects   - MyketBilling.java         Patches         - Verify & Consume|
|  - Portal Scraper   - Financial Disclaimers   - TargetSDK Fix   - Products Sync   |
+-----------------------------------------------------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                           IBO-TS PROJECT REPOSITORY                               |
|   `android/app/`  <--->  `backend/api/routes/`  <--->  `deepgraph/` (GitHub Repo)  |
+-----------------------------------------------------------------------------------+
```

---

## 3. Complete MCP Tools Catalog

| Tool Name | Scope | Description |
|---|---|---|
| `myket_audit_android` | Local Audit | Executes full compliance scan on `AndroidManifest.xml`, `build.gradle`, `MyketBilling.java`, and disclaimers. Returns compliance score (0-100). |
| `myket_auto_remediate` | Remediation | Applies surgical, policy-compliant code patches to fix reviewer objections (permissions, queries, targetSdk 34, disclaimers). |
| `myket_notifications_fetch`| Ingestion | Scrapes and categorizes alerts from the Myket developer console notification bell and tickets. |
| `myket_record_review_comment`| Ingestion | Ingests manual reviewer comments or rejection notices, converting them into actionable remediation tasks. |
| `myket_scrape_rules` | Knowledge | Scrapes and updates guidelines, SDK releases, and policies from `developer.myket.ir` and `github.com/myketstore`. |
| `myket_api_query` | Remote API | Executes authorized partner API operations using `X-Access-Token` (`verify_purchase`, `consume_purchase`, `list_products`, `get_application_info`). |
| `myket_full_lifecycle_review` | Master Pipeline | End-to-end autonomous flow: Checks notifications -> Scrapes rules -> Audits code -> Auto-fixes issues -> Reports 100% store readiness. |
| `deepgraph_sync_node` | Mesh | Returns node status, capabilities, and registration data for the DeepGraph multi-MCP platform. |

---

## 4. AI Orchestrator Key Generation & Auto-Revocation Policy

### The Single-Code Principle
To connect any AI manager or CLI to this MCP server, execute the generator script:
- **Linux / VPS / macOS:**
  ```bash
  bash api_for_ai_creator.sh
  ```
- **Windows (PowerShell):**
  ```powershell
  .\api_for_ai_creator.ps1
  # OR: python api_for_ai_creator.py
  ```

### Strict Auto-Revocation Contract:
1. **Zero Orphaned Keys:** Each run automatically invalidates, destroys, and logs the revocation of the previously active key.
2. **Cryptographic Entropy:** Generates a new 256-bit token (`MYKET_MCP_AI_<entropy>`) stored in `.ai_key.vault`.
3. **Zero Configuration Friction:** Outputs a ready-to-use JSON snippet tailored for AI orchestrator configuration files.

---

## 5. AI Orchestrator Configuration Presets

### A. Google Antigravity / Gemini CLI (`mcp_servers.json`)
```json
{
  "mcpServers": {
    "myket_mcp_ibo_ts": {
      "command": "python",
      "args": ["C:/Users/Administrator/Downloads/IBO-TS/myket_mcp_ibo-ts/server.py"],
      "env": {
        "MYKET_MCP_AI_KEY": "YOUR_GENERATED_AI_KEY",
        "MYKET_API_KEY": "YOUR_MYKET_PUBLIC_X_ACCESS_TOKEN",
        "MYKET_PACKAGE_NAME": "com.ibots.trading"
      }
    }
  }
}
```

### B. Claude Code (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "myket-ibo-ts": {
      "command": "python",
      "args": ["C:/Users/Administrator/Downloads/IBO-TS/myket_mcp_ibo-ts/server.py"],
      "env": {
        "MYKET_MCP_AI_KEY": "YOUR_GENERATED_AI_KEY",
        "MYKET_API_KEY": "YOUR_MYKET_PUBLIC_X_ACCESS_TOKEN"
      }
    }
  }
}
```

### C. Cursor IDE (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "myket-compliance": {
      "command": "python",
      "args": ["C:/Users/Administrator/Downloads/IBO-TS/myket_mcp_ibo-ts/server.py"]
    }
  }
}
```

---

## 6. Store Policy Compliance Matrix

| Regulation Domain | Myket Standard Requirement | IBO-TS Implementation Status |
|---|---|---|
| **Target SDK** | Android 14+ (`targetSdk 34`) | Verified: `targetSdk 34`, `compileSdk 34` |
| **Android 11+ Queries** | Explicit `<queries>` tag for `ir.mservices.market` and `InAppBillingService.BIND` | Enforced in `AndroidManifest.xml` |
| **Permissions** | Least privilege: `INTERNET`, `ACCESS_NETWORK_STATE`, `ir.mservices.market.BILLING`. Zero dangerous permissions. | Enforced in `AndroidManifest.xml` (No SMS, Camera, Location) |
| **In-App Billing** | Server-side verified via `developer.myket.ir/api/partners/.../tokens/{token}` and consumed | Fully implemented in `MyketBilling.java` & `backend/api/routes/subscription_routes.py` |
| **Network Security** | `android:usesCleartextTraffic="false"` and `@xml/network_security_config` | Enforced |
| **Financial Disclaimers** | Mandatory clear risk warning in Persian against false profit claims | Stored in `res/values-fa/strings.xml` (`financial_risk_disclaimer`) |
| **Obfuscation & Signing** | Minification enabled (`minifyEnabled true`), signed with v1 + v2 + v3 schemes | Configured in `build.gradle` |

---

## 7. DeepGraph & Multi-MCP GitHub Deployment
Under the **DeepGraph** architecture, this MCP and all future project MCPs are designed to live as independent modular nodes with their own GitHub repositories (private or public).

To publish `myket_mcp_ibo-ts` to a dedicated GitHub repository:
```bash
# Automated via GitHub CLI:
python deepgraph/init_github_repo.py --name ibo-ts-myket-mcp --visibility private

# Or via Bash:
bash deepgraph/init_github_repo.sh --name ibo-ts-myket-mcp --visibility private
```

