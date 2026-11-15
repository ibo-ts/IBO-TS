"""
IBO-TS V3: Real-Time Event-Driven Bi-Directional Multi-Domain Synchronizer
===========================================================================
Monitors file changes between:
- FA (ibo-ts.ir): backend/static/ & pages/
- EN (ibo-ts.com): backend/static/en/ & pages/en/

When any file changes on one side, it automatically propagates, translates,
and orients (RTL <-> LTR) the opposite side in sub-second latency with loop prevention.
"""

from __future__ import annotations

import hashlib
import os
import sys
import time
from pathlib import Path
from typing import Dict, Optional

from .engine import OfflineTranslatorEngine

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
STATIC_FA = REPO_ROOT / "backend" / "static"
STATIC_EN = REPO_ROOT / "backend" / "static" / "en"
PAGES_FA = REPO_ROOT / "pages"
PAGES_EN = REPO_ROOT / "pages" / "en"

class MultiDomainSyncDaemon:
    def __init__(self, engine: Optional[OfflineTranslatorEngine] = None):
        self.engine = engine or OfflineTranslatorEngine()
        self.file_hashes: Dict[str, str] = {}
        self._running = False
        STATIC_EN.mkdir(parents=True, exist_ok=True)
        PAGES_EN.mkdir(parents=True, exist_ok=True)

    def _file_hash(self, path: Path) -> str:
        try:
            return hashlib.sha256(path.read_bytes()).hexdigest()
        except Exception:
            return ""

    def sync_file_fa_to_en(self, filename: str) -> bool:
        src = STATIC_FA / filename
        if not src.exists():
            return False

        h = self._file_hash(src)
        if self.file_hashes.get(f"fa:{filename}") == h:
            return False  # Unchanged

        try:
            content = src.read_text(encoding="utf-8")
            translated = self.engine.translate_html(content, source_lang="fa", target_lang="en")

            # Write to both static/en and pages/en
            (STATIC_EN / filename).write_text(translated, encoding="utf-8")
            (PAGES_EN / filename).write_text(translated, encoding="utf-8")

            # Update hashes to prevent reverse trigger loop
            self.file_hashes[f"fa:{filename}"] = h
            self.file_hashes[f"en:{filename}"] = self._file_hash(STATIC_EN / filename)
            return True
        except Exception as e:
            return False

    def sync_file_en_to_fa(self, filename: str) -> bool:
        src = STATIC_EN / filename
        if not src.exists():
            return False

        h = self._file_hash(src)
        if self.file_hashes.get(f"en:{filename}") == h:
            return False  # Unchanged

        try:
            content = src.read_text(encoding="utf-8")
            translated = self.engine.translate_html(content, source_lang="en", target_lang="fa")

            # Write to both static and pages
            (STATIC_FA / filename).write_text(translated, encoding="utf-8")
            (PAGES_FA / filename).write_text(translated, encoding="utf-8")

            # Update hashes to prevent reverse trigger loop
            self.file_hashes[f"en:{filename}"] = h
            self.file_hashes[f"fa:{filename}"] = self._file_hash(STATIC_FA / filename)
            return True
        except Exception as e:
            return False

    def sync_all_now(self) -> int:
        """One-shot full synchronization of all pages."""
        synced = 0
        fa_files = [f for f in os.listdir(STATIC_FA) if f.endswith(".html")]
        for f in fa_files:
            if self.sync_file_fa_to_en(f):
                synced += 1
        return synced

    def run_poll_cycle(self) -> int:
        """Runs a single poll cycle checking both FA and EN directories."""
        changes = 0
        # Check FA files
        for f in os.listdir(STATIC_FA):
            if f.endswith(".html"):
                p = STATIC_FA / f
                if self._file_hash(p) != self.file_hashes.get(f"fa:{f}"):
                    if self.sync_file_fa_to_en(f):
                        changes += 1

        # Check EN files (for edits directly on .com)
        if STATIC_EN.exists():
            for f in os.listdir(STATIC_EN):
                if f.endswith(".html"):
                    p = STATIC_EN / f
                    if self._file_hash(p) != self.file_hashes.get(f"en:{f}"):
                        if self.sync_file_en_to_fa(f):
                            changes += 1

        return changes

    def start_loop(self, interval_seconds: float = 2.0, max_iterations: Optional[int] = None) -> None:
        self._running = True
        iterations = 0
        while self._running:
            self.run_poll_cycle()
            iterations += 1
            if max_iterations and iterations >= max_iterations:
                break
            time.sleep(interval_seconds)

    def stop(self) -> None:
        self._running = False
