#!/usr/bin/env python3
"""
Automated Database & Trade Journal Backup Utility
=================================================
Automates periodic cold/warm snapshots of:
- SQLite databases: data/vault.db, data/portfolio.db
- Trade logs: scanner_data/live_trades.csv, scanner_data/detected_signals.json
- Configs: backend/.env, scanner/.env, smart_analyzer_config.json

Maintains rolling backup retention (default: keeps last 14 snapshots).
"""

import datetime
import os
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
BACKUP_DIR = REPO_ROOT / "backups" / "snapshots"
MAX_SNAPSHOTS = 14

ITEMS_TO_BACKUP = [
    REPO_ROOT / "data" / "vault.db",
    REPO_ROOT / "scanner_data" / "live_trades.csv",
    REPO_ROOT / "scanner_data" / "live_trades.json",
    REPO_ROOT / "scanner_data" / "detected_signals.json",
    REPO_ROOT / "scanner" / "smart_analyzer_config.json",
]


def create_snapshot() -> Path:
    """Creates a timestamped snapshot of core state files."""
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    snapshot_path = BACKUP_DIR / f"snapshot_{now_str}"
    snapshot_path.mkdir(parents=True, exist_ok=True)

    copied = 0
    for src in ITEMS_TO_BACKUP:
        if src.exists():
            dest = snapshot_path / src.name
            try:
                shutil.copy2(src, dest)
                copied += 1
            except Exception as e:
                print(f"[BACKUP WARN] Failed to copy {src.name}: {e}")

    print(f"[BACKUP OK] Created snapshot at {snapshot_path} ({copied} files copied)")
    prune_old_snapshots()
    return snapshot_path


def prune_old_snapshots():
    """Removes older snapshots exceeding MAX_SNAPSHOTS."""
    if not BACKUP_DIR.exists():
        return

    snapshots = sorted([p for p in BACKUP_DIR.iterdir() if p.is_dir() and p.name.startswith("snapshot_")])
    while len(snapshots) > MAX_SNAPSHOTS:
        oldest = snapshots.pop(0)
        try:
            shutil.rmtree(oldest)
            print(f"[BACKUP PRUNE] Removed old snapshot {oldest.name}")
        except Exception as e:
            print(f"[BACKUP WARN] Could not prune {oldest.name}: {e}")


if __name__ == "__main__":
    create_snapshot()
