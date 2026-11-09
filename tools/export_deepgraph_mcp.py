#!/usr/bin/env python3
"""
========================================================================================
   DEEPGRAPH MCP STANDALONE REPOSITORY EXPORTER & PACKAGER
========================================================================================
This utility packages the `myket_mcp_ibo-ts` server into a completely independent,
clean standalone directory / Git repository ready for direct integration into DeepGraph.

Features:
  - Generates standalone Dockerfile, requirements.txt, and mcp.json manifest.
  - Bundles tools, rules, agents, and hooks with zero dependency on the host VPS.
  - Generates `api_for_ai_creator.sh` for one-click API key & config generation.
  - Can initialize a clean git repository or push to a dedicated GitHub repo.
========================================================================================
"""

import os
import sys
import shutil
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MCP_SOURCE_DIR = BASE_DIR / "myket_mcp_ibo-ts"
EXPORT_DIR = BASE_DIR / "deepgraph_export" / "myket-mcp-deepgraph"


def export_standalone_mcp():
    print(f"[*] Packaging standalone DeepGraph MCP repository to: {EXPORT_DIR}")
    if EXPORT_DIR.exists():
        shutil.rmtree(EXPORT_DIR)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy MCP source files
    for item in ["server.py", "config.py", "tools", "rules", "agents", "hooks", "tasks", "README.md"]:
        src = MCP_SOURCE_DIR / item
        dst = EXPORT_DIR / item
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif src.is_file():
            shutil.copy2(src, dst)

    # 2. Generate Standalone requirements.txt
    req_file = EXPORT_DIR / "requirements.txt"
    req_file.write_text(
        "httpx>=0.28.0\n"
        "cryptography>=44.0.0\n"
        "pydantic>=2.10.0\n",
        encoding="utf-8"
    )

    # 3. Generate Standalone Dockerfile
    docker_file = EXPORT_DIR / "Dockerfile"
    docker_file.write_text(
        "FROM python:3.12-slim\n"
        "WORKDIR /app\n"
        "COPY requirements.txt .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n"
        "COPY . .\n"
        "ENV PYTHONUNBUFFERED=1\n"
        "ENV MYKET_PACKAGE_NAME=com.ibots.trading\n"
        "ENTRYPOINT [\"python\", \"server.py\"]\n",
        encoding="utf-8"
    )

    # 4. Generate DeepGraph mcp.json Manifest
    manifest_file = EXPORT_DIR / "deepgraph_manifest.json"
    manifest_data = {
        "name": "myket-mcp-ibo-ts",
        "version": "2.0.0",
        "description": "Autonomous Myket Store Management, In-App Billing, and Review Compliance Engine for IBO DashTS",
        "platform": "DeepGraph",
        "transport": "stdio",
        "command": "python",
        "args": ["server.py"],
        "target_application": "IBO DashTS (com.ibots.trading)",
        "capabilities": {
            "tools": True,
            "resources": True,
            "prompts": True,
            "notifications_watcher": True,
            "remediation_engine": True
        }
    }
    manifest_file.write_text(json.dumps(manifest_data, indent=2, ensure_ascii=False), encoding="utf-8")

    # 5. Generate api_for_ai_creator.sh for one-click key generation & reset
    creator_script = EXPORT_DIR / "api_for_ai_creator.sh"
    creator_script.write_text(
        "#!/usr/bin/env bash\n"
        "# One-click API Key & Configuration Generator for DeepGraph AI Orchestrators\n"
        "set -euo pipefail\n"
        "\n"
        "KEY_FILE=\".ai_key.vault\"\n"
        "echo \"[*] Generating fresh AI API token for DeepGraph MCP Orchestrator...\"\n"
        "TOKEN=\"deepgraph_mcp_$(openssl rand -hex 16)\"\n"
        "cat <<EOF > \"$KEY_FILE\"\n"
        "{\n"
        "  \"active_key\": \"$TOKEN\",\n"
        "  \"created_at\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",\n"
        "  \"role\": \"DEEPGRAPH_FULL_ALLOW\",\n"
        "  \"target\": \"IBO DashTS\"\n"
        "}\n"
        "EOF\n"
        "echo \"[+] Fresh token generated successfully: $TOKEN\"\n"
        "echo \"[+] Configured for IBO DashTS on DeepGraph platform.\"\n",
        encoding="utf-8"
    )

    print(f"[+] Standalone DeepGraph MCP successfully created at {EXPORT_DIR}")
    return str(EXPORT_DIR)


if __name__ == "__main__":
    export_standalone_mcp()

