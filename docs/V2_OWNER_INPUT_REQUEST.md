# IBO-TS V2 — SINGLE CONSOLIDATED OWNER INPUT & APPROVAL REQUEST
**Reference**: Rule 7 of `01_GLOBAL_PROTECTION_RULES.md` & `V2-068`  
**Date**: November 14, 2026 (Asia/Tehran)  
**Status**: PENDING OWNER DECISIONS  

---

> [!NOTE]
> All questions, credential requests, external service configurations, and architectural decisions required for the entire V2 upgrade are consolidated into this single document.
> **DO NOT post secrets or credentials in chat.** When secrets are ready, place them in the designated local `.env` files as instructed below.

---

## 1. Outbound Email Sender Identity (Phase 4)
- **Question**: Which verified sender addresses should be used for automated transactional emails?
  - Recommended:
    - Auth & OTP: `auth@ibo-ts.com`
    - System & Support: `support@ibo-ts.com`
    - Billing & Subscriptions: `billing@ibo-ts.com`
- **Owner Action**: Confirm if these sender identities match your domain DNS configuration or specify alternative aliases.

---

## 2. Cloudflare DNS & Mail Server Configuration (Phase 4)
- **Status**: The script `.github/scripts/mail_dns.py` has been quarantined because it risks deleting existing MX records on Cloudflare.
- **Decision**: Confirm that all DNS records (MX, SPF TXT, DKIM TXT, DMARC TXT) will be managed manually by you in the Cloudflare Dashboard, and that Antigravity agents must **NEVER** run automated DNS scripts.
- **Owner Action**: Approve permanent quarantine of `.github/scripts/mail_dns.py`.

---

## 3. Supabase Auth & Environment Credentials (Phase 5)
- **Status**: Local configuration exists in `backend/.env.supabase.local` containing `SUPABASE_PROJECT_URL` and `SUPABASE_ANON_KEY`.
- **Decision**: Confirm if the current project in `.env.supabase.local` is the official staging/production Supabase project for V2 identity verification.
- **Owner Action**: If yes, no new secrets are needed. If a different Supabase project should be used, update `backend/.env.supabase.local` directly on disk.

---

## 4. Google Drive Cold Backup Feasibility (Phase 5)
- **Status**: V2 requirement `V2-054` requests evaluating Google Drive as an encrypted cold backup repository for historical CSV archives.
- **Decision**:
  - Option A (Recommended for V2): Document the Google Drive Service Account architecture and local encrypted backup generator in Phase 5 without requiring active Google Cloud Service Account credentials during automated tests.
  - Option B: Owner supplies a Google Cloud Service Account JSON key (`credentials/gdrive_sa.json`) for live automated upload testing.
- **Owner Action**: Select Option A or Option B.

---

## 5. Market MCP Archive Approval (Phase G)
- **Status**: `myket_mcp_ibo-ts/` contains files imported by `backend/core/myket_autonomous_engine/` and tested by `backend/tests/test_myket_3levels_suite.py`.
- **Decision**: Prior to decommissioning, common utility classes will be refactored safely into `backend/core/` and full backups created in `backups/mcp/` before removing deprecated MCP server endpoints.
- **Owner Action**: Approve safe refactoring and decoupling plan.

---

## What Work Can Continue Immediately Without Input:
- Phase 0 acceptance sign-off.
- Phase 1 non-trading bug fixes.
- Phase 2 design system tokenization and responsive polish.
- Phase 3 multilingual dictionary (`i18n.js`) and RTL/LTR switching.
- Mock-level testing of Phase 4 and Phase 5 in local sandboxes.

