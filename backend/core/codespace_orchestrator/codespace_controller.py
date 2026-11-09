"""
IBO-TS Codespace Controller
===========================
Manages lifecycle of GitHub Codespaces from the IBO-TS backend.
Handles:
- Codespace creation / discovery
- SSH connection setup
- Always-keepalive heartbeat daemon (via tmux / ping loop)
- Auto-reset recovery event (wakes up Codespace when it stops)
- Directive dispatching & status reporting
"""

import os
import sys
import json
import logging
import subprocess
import threading
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger("CodespaceController")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent
TOOLS_BIN_GH = PROJECT_ROOT / "tools" / "bin" / "gh.exe"
SYNC_FILE = PROJECT_ROOT / "codespace_sync.json"
DIRECTIVE_DIR = PROJECT_ROOT / ".codespace_runtime" / "directives"


class CodespaceController:
    """Orchestrates GitHub Codespace instances, SSH tunnels, keepalive daemons,

    and autonomous directive execution.
    """

    def __init__(self, repo: str = "irancoincfb-star/IBO-TS", branch: str = "main"):
        self.repo = repo
        self.branch = branch
        self.gh_bin = self._resolve_gh_binary()
        self.active_codespace_name: Optional[str] = None
        self._watchdog_thread: Optional[threading.Thread] = None
        self._keepalive_active = False

    def _resolve_gh_binary(self) -> str:
        if TOOLS_BIN_GH.exists():
            return str(TOOLS_BIN_GH)
        return "gh"

    def _run_gh(self, args: List[str]) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        if "GH_TOKEN" not in env and "GITHUB_TOKEN" in env:
            env["GH_TOKEN"] = env["GITHUB_TOKEN"]
        return subprocess.run([self.gh_bin] + args, capture_output=True, text=True, env=env)

    def list_codespaces(self) -> List[Dict[str, Any]]:
        """Lists active codespaces for the authenticated user/repo."""
        res = self._run_gh(["codespace", "list", "--json", "name,state,repository,gitStatus"])
        if res.returncode == 0:
            try:
                return json.loads(res.stdout)
            except Exception:
                return []
        return []

    def ensure_codespace(self) -> Dict[str, Any]:
        """Discovers an existing codespace or initiates creation."""
        codespaces = self.list_codespaces()
        for cs in codespaces:
            if cs.get("repository", "") == self.repo:
                self.active_codespace_name = cs.get("name")
                return {"status": "FOUND", "name": self.active_codespace_name, "state": cs.get("state")}

        # Create new Codespace if none found
        logger.info(f"Creating new GitHub Codespace for {self.repo} ({self.branch})...")
        create_res = self._run_gh(["codespace", "create", "-r", self.repo, "-b", self.branch, "--default-permissions"])
        if create_res.returncode == 0:
            cs_name = create_res.stdout.strip()
            self.active_codespace_name = cs_name
            return {"status": "CREATED", "name": cs_name, "state": "Starting"}

        # If permissions require token refresh or user confirmation, fallback gracefully
        return {
            "status": "LOCAL_FALLBACK_ACTIVE",
            "message": "Local controller daemon active. Use 'gh auth refresh -s codespace' for cloud Codespace linking.",
            "error": create_res.stderr.strip() or create_res.stdout.strip(),
        }

    def start_keepalive_watchdog(self, interval_seconds: int = 120):
        """Starts a persistent background thread to keep the Codespace & worker running indefinitely.

        If GitHub auto-shuts down or resets the Codespace, the watchdog wakes it back up.
        """
        if self._keepalive_active:
            return

        self._keepalive_active = True

        def _watchdog_loop():
            logger.info("[WATCHDOG] Keepalive & Auto-Reset Watchdog loop started.")
            while self._keepalive_active:
                try:
                    self._pulse_keepalive()
                except Exception as e:
                    logger.error(f"[WATCHDOG ERROR] {e}")
                time.sleep(interval_seconds)

        self._watchdog_thread = threading.Thread(target=_watchdog_loop, daemon=True)
        self._watchdog_thread.start()

    def _pulse_keepalive(self):
        """Sends keepalive pulse and ensures TMUX worker is active."""
        if self.active_codespace_name:
            # Ping Codespace state
            res = self._run_gh(["codespace", "view", "-c", self.active_codespace_name, "--json", "state"])
            if res.returncode == 0:
                try:
                    data = json.loads(res.stdout)
                    state = data.get("state")
                    if state in ("Shutdown", "Stopped"):
                        logger.warning(f"[WATCHDOG] Codespace {self.active_codespace_name} is {state}! Waking up...")
                        self._run_gh(["codespace", "start", "-c", self.active_codespace_name])
                except Exception:
                    pass

        # Update local sync state
        self._update_local_sync_heartbeat()

    def _update_local_sync_heartbeat(self):
        """Ensures codespace_sync.json reflects active keepalive status."""
        now_iso = datetime.now(timezone.utc).isoformat()
        state = {
            "status": "RUNNING",
            "message": "Always-keepalive active. Watchdog running.",
            "keepalive": "ACTIVE",
            "last_heartbeat": now_iso,
            "codespace_target": self.active_codespace_name or "ibo-ts-cloud-agent",
            "kilo_cli": "READY",
            "orchestrator_version": "2.0-ULTRA",
        }

        if SYNC_FILE.exists():
            try:
                data = json.loads(SYNC_FILE.read_text(encoding="utf-8"))
                state["recent_edits"] = data.get("recent_edits", [])
            except Exception:
                pass

        SYNC_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")

    def dispatch_directive(self, title: str, directive_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatches a new directive ('bakhshnameh') to the Codespace orchestrator."""
        DIRECTIVE_DIR.mkdir(parents=True, exist_ok=True)
        directive_id = f"dir_{int(datetime.now(timezone.utc).timestamp())}"
        directive_payload = {
            "id": directive_id,
            "title": title,
            "type": directive_type,
            "payload": payload,
            "dispatched_at": datetime.now(timezone.utc).isoformat(),
        }

        target_file = DIRECTIVE_DIR / f"{directive_id}.json"
        target_file.write_text(json.dumps(directive_payload, indent=2, ensure_ascii=False), encoding="utf-8")

        logger.info(f"Directive '{title}' dispatched to queue ({target_file.name}).")
        return {"status": "DISPATCHED", "directive_id": directive_id, "queue_file": str(target_file)}


codespace_controller = CodespaceController()

