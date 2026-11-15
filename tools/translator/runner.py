"""
IBO-TS V3: Autonomous 24/7 Multi-Domain Translator & Synchronization Runner
=============================================================================
Daemon script running as a background service:
1. Immediately performs full-pass synchronization.
2. Polls for changes every 2 seconds across FA (.ir) and EN (.com).
3. Maintains Keepalive heartbeat & enforces strict <120MB RAM ceiling.
4. Preserves exact glossary terms and avoids creative hallucination.
"""

from __future__ import annotations

import os
import sys
import time
import logging
from pathlib import Path

# Add project root to sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.translator.sync_daemon import MultiDomainSyncDaemon
from tools.translator.keepalive import CodespaceKeepaliveWatchdog

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(REPO_ROOT / "logs" / "translator_daemon.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("translator_runner")

def main():
    logger.info("Starting IBO-TS V3 Autonomous Translator & Bi-directional Sync Daemon...")
    (REPO_ROOT / "logs").mkdir(parents=True, exist_ok=True)

    daemon = MultiDomainSyncDaemon()
    watchdog = CodespaceKeepaliveWatchdog(interval=30.0)

    # Step 1: Initial full-pass synchronization
    logger.info("Executing initial full-pass baseline synchronization...")
    synced = daemon.sync_all_now()
    logger.info(f"Initial sync complete: {synced} pages synchronized across .ir and .com.")

    # Step 2: Continuous monitoring loop
    logger.info("Entering 24/7 continuous event poll loop (interval: 2.0s)...")
    last_heartbeat = time.time()
    watchdog.run_one_beat()

    while True:
        try:
            changes = daemon.run_poll_cycle()
            if changes > 0:
                logger.info(f"Detected {changes} changed page(s); translated and synchronized instantly.")

            # Periodic heartbeat & memory hygiene every 30s
            if time.time() - last_heartbeat >= 30.0:
                watchdog.run_one_beat()
                last_heartbeat = time.time()

            time.sleep(2.0)
        except KeyboardInterrupt:
            logger.info("Stopping translator daemon gracefully.")
            break
        except Exception as e:
            logger.error(f"Error in sync loop: {e}", exc_info=True)
            time.sleep(5.0)

if __name__ == "__main__":
    main()

