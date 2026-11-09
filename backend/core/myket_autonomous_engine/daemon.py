"""
IBO-TS Autonomous Myket Engine Background Daemon
================================================
Continuous 24/7 background worker running inside the backend process (or standalone).
Executes autonomous planning, Myket rule formulation, notification inspection,
surgical code remediation, and edition publishing without requiring Antigravity.
"""

import time
import asyncio
import logging
import threading
from datetime import datetime, timezone, timedelta
from pathlib import Path

logger = logging.getLogger("MyketAutonomousDaemon")

from .planner import planner
from .auto_deployer import auto_deployer

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent

# Import auditor and remediator if available
try:
    import sys
    if str(PROJECT_ROOT / "myket_mcp_ibo-ts") not in sys.path:
        sys.path.append(str(PROJECT_ROOT / "myket_mcp_ibo-ts"))
    from tools.code_auditor import MyketCodeAuditor
    from tools.code_remediator import MyketCodeRemediator
    from tools.web_scraper import MyketScraper
except Exception as e:
    logger.warning(f"Could not import myket_mcp_ibo_ts tools directly: {e}")
    MyketCodeAuditor = None
    MyketCodeRemediator = None
    MyketScraper = None


class MyketAutonomousDaemon:
    def __init__(self, cycle_interval_seconds: int = 60):
        self.interval = cycle_interval_seconds
        self.is_running = False
        self._thread: threading.Thread = None

    def start_in_background(self):
        """Launches the autonomous engine in a persistent background daemon thread."""
        if self.is_running:
            logger.info("[AUTONOMOUS-ENGINE] Already running.")
            return

        self.is_running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="MyketAutonomousEngineThread")
        self._thread.start()
        logger.info("[AUTONOMOUS-ENGINE] Background daemon successfully launched.")

    def stop(self):
        self.is_running = False

    def _run_loop(self):
        logger.info("[AUTONOMOUS-ENGINE] Initializing Planner, Rules Taxonomy, and Editions Roadmap...")

        # Step 1: Immediate execution on startup
        try:
            from .guardian import guardian
            planner.synthesize_and_write_all()
            asyncio.run(guardian.run_full_autonomous_cycle())
            auto_deployer.create_new_edition(
                summary_fa="Fa'alsazi-ye Autonomous Planner & Continuous Deploy Engine dar Backend",
                summary_en="Autonomous Myket Planner initialized with full-access auto-edit & deployment capabilities.",
                module_name="AutonomousEngine",
                bump_version=False,
            )
        except Exception as e:
            logger.error(f"[AUTONOMOUS-ENGINE] Startup synthesis error: {e}")

        # Step 2: Continuous monitoring & auto-action loop
        iteration = 0
        while self.is_running:
            iteration += 1
            now_str = datetime.now(timezone.utc).strftime("%H:%M:%S")

            try:
                from .guardian import guardian
                asyncio.run(guardian.run_full_autonomous_cycle())

                # 1. Audit check
                if MyketCodeAuditor:
                    auditor = MyketCodeAuditor()
                    audit_res = auditor.audit_all()
                    if audit_res.get("issues") and MyketCodeRemediator:
                        logger.warning("[AUTONOMOUS-ENGINE] Issues detected! Triggering auto-remediator...")
                        remediator = MyketCodeRemediator()
                        remediator.apply_standard_myket_fixes()

                # 2. Re-synthesize rules and roadmap periodically (every 5 cycles)
                if iteration % 5 == 0:
                    planner.synthesize_and_write_all()
                    logger.info(f"[AUTONOMOUS-ENGINE] Periodic roadmap & rule audit pulse at {now_str}")

            except Exception as e:
                logger.error(f"[AUTONOMOUS-ENGINE ERROR] {e}")

            time.sleep(self.interval)


myket_daemon = MyketAutonomousDaemon()

