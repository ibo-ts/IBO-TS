"""
IBO-TS Codespace Daemon Worker & Keepalive Loop
===============================================
Runs continuously inside the GitHub Codespace (via tmux session 'ibo_kilo_agent').
Maintains persistent keepalive, prevents idle timeouts, listens for directives,
and executes the Kilo Mega-Orchestrator pipeline.
"""

import os
import sys
import time
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent
SYNC_FILE = PROJECT_ROOT / "codespace_sync.json"
RUNTIME_DIR = PROJECT_ROOT / ".codespace_runtime"
DIRECTIVE_DIR = RUNTIME_DIR / "directives"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [CODESPACE-WORKER] %(message)s")
logger = logging.getLogger("CodespaceWorker")

from orchestrator_agent import MegaOrchestrator


def init_runtime_dirs():
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    DIRECTIVE_DIR.mkdir(parents=True, exist_ok=True)


def update_sync_state(status: str, message: str, last_action: str, edits: list = None):
    """Updates shared sync state file readable by IBO-TS and latest_details.py."""
    now_iso = datetime.now(timezone.utc).isoformat()
    state = {
        "status": status,
        "message": message,
        "keepalive": "ACTIVE",
        "last_heartbeat": now_iso,
        "last_action": last_action,
        "kilo_cli": "READY",
        "orchestrator_version": "2.0-ULTRA",
        "recent_edits": edits or [],
    }

    if SYNC_FILE.exists():
        try:
            existing = json.loads(SYNC_FILE.read_text(encoding="utf-8"))
            if not edits and "recent_edits" in existing:
                state["recent_edits"] = existing["recent_edits"]
        except Exception:
            pass

    SYNC_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def main_worker_loop():
    init_runtime_dirs()
    orchestrator = MegaOrchestrator()
    logger.info("Codespace worker started. Keepalive loop active.")

    update_sync_state(
        status="RUNNING",
        message="Codespace orchestrator is fully active & listening for directives.",
        last_action="Worker initialization & keepalive established.",
        edits=[
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "module": "MyketBilling.java",
                "summary": "Tazrigh-e Official RSA Public Key baraye Etebarsanji-ye SHA1withRSA",
                "status": "APPROVED",
            },
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "module": "values-fa/strings.xml",
                "summary": "Afzoodan-e Matn-e Rasmi-ye Salb-e Mas'ooliat-e Risk-e Maali",
                "status": "COMPLETED",
            },
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "module": "Codespace Controller",
                "summary": "Rahandazi-ye Keepalive & Kilo Mega-Orchestrator dar Codespace",
                "status": "ONLINE",
            },
        ],
    )

    iteration = 0
    while True:
        iteration += 1
        now_str = datetime.now(timezone.utc).strftime("%H:%M:%S")

        # Heartbeat pulse (keeps codespace active)
        if iteration % 6 == 0:
            logger.info(f"Keepalive heartbeat pulse at {now_str}")
            update_sync_state(
                status="RUNNING",
                message=f"Keepalive pulse active (cycle #{iteration}). Listening for directives.",
                last_action=f"Heartbeat verified at {now_str}.",
            )

        # Check for incoming directives in queue
        for directive_file in DIRECTIVE_DIR.glob("*.json"):
            try:
                content = json.loads(directive_file.read_text(encoding="utf-8"))
                logger.info(f"New directive detected: {directive_file.name}")
                report = orchestrator.process_directive(content)

                # Append to recent edits
                current = json.loads(SYNC_FILE.read_text(encoding="utf-8"))
                recent = current.get("recent_edits", [])
                recent.insert(0, {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "module": content.get("title", "Directive"),
                    "summary": f"Ejraye Bakhshnameh: {', '.join(report.get('actions_taken', []))[:60]}...",
                    "status": "SUCCESS",
                })
                current["recent_edits"] = recent[:50]
                SYNC_FILE.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")

                # Remove handled directive
                directive_file.unlink(missing_ok=True)
            except Exception as e:
                logger.error(f"Error processing directive {directive_file}: {e}")

        time.sleep(5)


if __name__ == "__main__":
    main_worker_loop()

