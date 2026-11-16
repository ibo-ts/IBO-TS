#!/usr/bin/env python3
"""
IBO-TS Multi-Domain Autonomous Synchronization Engine (Deep-Engine Backed)
===========================================================================
Maintains real-time bi-directional parity between:
  - ibo-ts.ir  (Persian / RTL, backend/static/)
  - ibo-ts.com (English / LTR, backend/static/en/)

Leverages DeepHybridTranslator with persistent Translation Memory,
guaranteeing 0 Persian leaks and full typography and layout adherence.
"""

import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools.translator.sync_daemon import MultiDomainSyncDaemon

def main():
    daemon = MultiDomainSyncDaemon()
    print("[*] Performing initial one-shot bi-directional synchronization...")
    count = daemon.sync_all_now()
    print(f"[*] Initial sync complete: {count} files processed.")

    if "--watch" in sys.argv:
        print("[*] Starting multi-domain watcher loop (polling every 3.0s)...")
        try:
            daemon.start_loop(interval_seconds=3.0)
        except KeyboardInterrupt:
            print("[*] Multi-domain sync watcher stopped by user.")

if __name__ == "__main__":
    main()
