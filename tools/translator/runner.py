"""
IBO-TS V3: Autonomous 24/7 Multi-Domain Translator & Continuous Git Auto-Deploy Engine
========================================================================================
1. Monitors .ir and .com static pages every 2.0s.
2. Immediately translates and syncs changes bi-directionally.
3. Automatically commits and pushes translation updates to GitHub repository.
4. Maintains Codespace keepalive heartbeat & enforces <120MB memory limit.
5. 100% Zero-Touch: no manual intervention required.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import logging
from pathlib import Path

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
logger = logging.getLogger("auto_deploy_translator")

def _auto_git_deploy(changes_count: int) -> bool:
    """Safely stages translation files, commits, and pushes to GitHub."""
    try:
        # Check if there are unstaged changes in static/pages
        status_res = subprocess.run(
            ["git", "status", "--porcelain", "backend/static", "pages"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True
        )
        if not status_res.stdout.strip():
            return False

        logger.info(f"Staging {changes_count} updated translation file(s)...")
        subprocess.run(["git", "add", "backend/static", "pages", "tools/translator", "codespace_sync.json"], cwd=str(REPO_ROOT), check=True)

        commit_msg = f"i18n(auto-deploy): sync bilingual pages ({changes_count} modified) [skip ci]"
        subprocess.run(["git", "commit", "-m", commit_msg], cwd=str(REPO_ROOT), check=True)

        logger.info("Pushing updates to GitHub origin/main...")
        push_res = subprocess.run(["git", "push", "origin", "main"], cwd=str(REPO_ROOT), capture_output=True, text=True)
        if push_res.returncode == 0:
            logger.info("Successfully deployed and pushed translations to GitHub.")
            return True
        else:
            logger.warning(f"Git push failed (will retry next cycle): {push_res.stderr}")
            return False
    except Exception as exc:
        logger.error(f"Git auto-deploy error: {exc}")
        return False

def main():
    logger.info("Starting IBO-TS V3 Autonomous Translator with Zero-Touch GitHub Auto-Deploy...")
    (REPO_ROOT / "logs").mkdir(parents=True, exist_ok=True)

    daemon = MultiDomainSyncDaemon()
    watchdog = CodespaceKeepaliveWatchdog(interval=30.0)

    # Initial sync
    synced = daemon.sync_all_now()
    logger.info(f"Initial sync complete: {synced} pages synchronized.")
    _auto_git_deploy(synced)

    logger.info("Entering 24/7 continuous monitor & auto-deploy loop (interval: 2.0s)...")
    last_heartbeat = time.time()
    watchdog.run_one_beat()

    while True:
        try:
            changes = daemon.run_poll_cycle()
            if changes > 0:
                logger.info(f"Detected {changes} changed page(s); translated and synchronized instantly.")
                _auto_git_deploy(changes)

            if time.time() - last_heartbeat >= 30.0:
                watchdog.run_one_beat()
                last_heartbeat = time.time()

            time.sleep(2.0)
        except KeyboardInterrupt:
            logger.info("Stopping translator auto-deploy daemon.")
            break
        except Exception as e:
            logger.error(f"Error in sync loop: {e}", exc_info=True)
            time.sleep(5.0)

if __name__ == "__main__":
    main()
