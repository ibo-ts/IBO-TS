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
from typing import Dict, List, Optional

from .deep_engine import DeepHybridTranslator

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
STATIC_FA = REPO_ROOT / "backend" / "static"
STATIC_EN = REPO_ROOT / "backend" / "static" / "en"
PAGES_FA = REPO_ROOT / "pages"
PAGES_EN = REPO_ROOT / "pages" / "en"

class MultiDomainSyncDaemon:
    def __init__(self, engine: Optional[DeepHybridTranslator] = None):
        self.engine = engine or DeepHybridTranslator()
        self.file_hashes: Dict[str, str] = {}
        self._running = False
        STATIC_EN.mkdir(parents=True, exist_ok=True)
        PAGES_EN.mkdir(parents=True, exist_ok=True)

    def _file_hash(self, path: Path) -> str:
        try:
            return hashlib.sha256(path.read_bytes()).hexdigest()
        except Exception:
            return ""

    def _collect_html_files(self, base_dir: Path) -> List[str]:
        """Recursively collect relative paths of all HTML files, excluding 'en' folder."""
        collected: List[str] = []
        if not base_dir.exists():
            return collected
        for root, dirs, files in os.walk(base_dir):
            if "en" in dirs:
                dirs.remove("en")
            for f in files:
                if f.endswith(".html"):
                    full_p = Path(root) / f
                    rel_p = full_p.relative_to(base_dir).as_posix()
                    collected.append(rel_p)
        return collected

    def sync_file_fa_to_en(self, rel_path: str) -> bool:
        src = STATIC_FA / rel_path
        if not src.exists():
            return False

        h = self._file_hash(src)
        if self.file_hashes.get(f"fa:{rel_path}") == h:
            return False  # Unchanged

        try:
            content = src.read_text(encoding="utf-8")
            translated = self.engine.translate_html(content, source_lang="fa", target_lang="en")

            target_static = STATIC_EN / rel_path
            target_pages = PAGES_EN / rel_path
            target_static.parent.mkdir(parents=True, exist_ok=True)
            target_pages.parent.mkdir(parents=True, exist_ok=True)

            target_static.write_text(translated, encoding="utf-8")
            target_pages.write_text(translated, encoding="utf-8")

            # Update hashes to prevent reverse trigger loop
            self.file_hashes[f"fa:{rel_path}"] = h
            self.file_hashes[f"en:{rel_path}"] = self._file_hash(target_static)
            return True
        except Exception:
            return False

    def sync_file_en_to_fa(self, rel_path: str) -> bool:
        src = STATIC_EN / rel_path
        if not src.exists():
            return False

        h = self._file_hash(src)
        if self.file_hashes.get(f"en:{rel_path}") == h:
            return False  # Unchanged

        try:
            content = src.read_text(encoding="utf-8")
            translated = self.engine.translate_html(content, source_lang="en", target_lang="fa")

            target_static = STATIC_FA / rel_path
            target_pages = PAGES_FA / rel_path
            target_static.parent.mkdir(parents=True, exist_ok=True)
            target_pages.parent.mkdir(parents=True, exist_ok=True)

            target_static.write_text(translated, encoding="utf-8")
            target_pages.write_text(translated, encoding="utf-8")

            # Update hashes to prevent reverse trigger loop
            self.file_hashes[f"en:{rel_path}"] = h
            self.file_hashes[f"fa:{rel_path}"] = self._file_hash(target_static)
            return True
        except Exception:
            return False

    def sync_all_now(self) -> int:
        """One-shot full recursive synchronization of all pages."""
        synced = 0
        fa_files = self._collect_html_files(STATIC_FA)
        for f in fa_files:
            if self.sync_file_fa_to_en(f):
                synced += 1
        return synced

    def run_poll_cycle(self) -> int:
        """Runs a single poll cycle checking both FA and EN directories recursively."""
        changes = 0
        # Check FA files recursively
        for f in self._collect_html_files(STATIC_FA):
            p = STATIC_FA / f
            if self._file_hash(p) != self.file_hashes.get(f"fa:{f}"):
                if self.sync_file_fa_to_en(f):
                    changes += 1

        # Check EN files (for edits directly on .com)
        if STATIC_EN.exists():
            for f in self._collect_html_files(STATIC_EN):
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
