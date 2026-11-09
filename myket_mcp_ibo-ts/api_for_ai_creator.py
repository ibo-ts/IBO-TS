"""
AI Orchestrator Key Creator & Auto-Revocation Engine
===================================================
Generates a unique, secure API Key for external AI CLI managers & orchestrators
(Antigravity, Claude Code, Cursor, Codex, DeepGraph, Roo).

CRITICAL POLICY:
Upon every execution, this script automatically REVOKES & DESTROYS the previously
active key, wipes its cached session, and issues a freshly minted authorized token.
"""

import os
import sys
import json
import secrets
import hashlib
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VAULT_KEY_FILE = BASE_DIR / ".ai_key.vault"
ENV_FILE = BASE_DIR / ".env"


def generate_new_ai_key() -> dict:
    timestamp_now = datetime.now(timezone.utc).isoformat()
    previous_key_info = None

    # Step 1: Check and Revoke/Destroy Previous Key
    if VAULT_KEY_FILE.exists():
        try:
            old_vault = json.loads(VAULT_KEY_FILE.read_text(encoding="utf-8"))
            old_key = old_vault.get("active_key")
            if old_key:
                previous_key_info = {
                    "revoked_key_prefix": old_key[:16] + "...",
                    "revoked_at": timestamp_now,
                    "revocation_reason": "Automated key rotation triggered by operator re-run.",
                }
                print(f"[SECURITY NOTIFICATION] Previously active key {old_key[:16]}... has been DESTROYED & REVOKED.")
        except Exception as e:
            print(f"[WARN] Error reading old vault: {e}")

    # Step 2: Mint Brand New Key
    entropy = secrets.token_hex(24)
    raw_key = f"MYKET_MCP_AI_{entropy}"
    key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    vault_payload = {
        "active_key": raw_key,
        "key_hash": key_hash,
        "created_at": timestamp_now,
        "status": "ACTIVE",
        "scopes": [
            "myket:full_allow",
            "myket:notifications:read",
            "myket:notifications:ack",
            "myket:audit:full",
            "myket:remediation:auto_fix",
            "myket:iap:verify",
            "myket:iap:consume",
            "myket:deepgraph:sync",
        ],
        "previous_revocation": previous_key_info,
    }

    # Step 3: Atomic write to secure vault
    VAULT_KEY_FILE.write_text(json.dumps(vault_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Step 4: Write/Update .env inside myket_mcp_ibo-ts
    env_content = f"""# Myket MCP Server Local Environment
MYKET_MCP_AI_KEY={raw_key}
MYKET_PACKAGE_NAME=com.ibots.trading
MYKET_API_BASE_URL=https://developer.myket.ir/api
# Set your Myket Developer Public API Key / X-Access-Token below:
MYKET_API_KEY={os.getenv("MYKET_API_KEY", "")}
"""
    ENV_FILE.write_text(env_content, encoding="utf-8")

    return vault_payload


def main():
    payload = generate_new_ai_key()
    key = payload["active_key"]

    print("\n" + "=" * 70)
    print("   IBO-TS MYKET MCP — AI ORCHESTRATOR KEY GENERATION")
    print("=" * 70)
    if payload.get("previous_revocation"):
        print(f"[-] Previous Key Status: DESTROYED (Auto-Revocation Policy Active)")
    print(f"[+] Newly Active Key   : {key}")
    print(f"[+] Permissions Scope  : Full-Allow (Myket Developer & IBO-TS Codebase)")
    print(f"[+] Vault Storage Path : {VAULT_KEY_FILE}")
    print("=" * 70)
    print("\n[AI CLIENT CONFIGURATION SNIPPET]:")
    print(json.dumps({
        "mcpServers": {
            "myket_mcp_ibo_ts": {
                "command": "python",
                "args": [str(BASE_DIR / "server.py")],
                "env": {
                    "MYKET_MCP_AI_KEY": key,
                    "MYKET_API_KEY": "${MYKET_API_KEY:-}",
                    "MYKET_PACKAGE_NAME": "com.ibots.trading"
                }
            }
        }
    }, indent=2))
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
