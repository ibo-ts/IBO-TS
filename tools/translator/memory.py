"""
IBO-TS V3: Offline Translation Memory & Invariant Filter
=========================================================
SQLite-backed persistent translation memory with exact SHA256 hashing,
revision management, and strict tokenization for immutable financial values.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DB_PATH = REPO_ROOT / "data" / "translation_memory_v3.db"

# Strict regex for numbers, tickers, technical codes, and URLs
IMMUTABLE_PATTERNS = [
    re.compile(r"https?://[^\s<>\"']+"),
    re.compile(r"\b[A-Z0-9]{3,10}(?:/[A-Z0-9]{3,10}|USDT|BTC|ETH|IRR|TOMAN)?\b"),
    re.compile(r"[-+]?\d*\.?\d+(?:%|x|X)?"),
    re.compile(r"v\d+\.\d+\.\d+"),
    re.compile(r"\{\{[^}]+\}\}"),
    re.compile(r"\b(?:TP|SL|PnL|PNL|RTL|LTR|API|JWT|ES256|RS256|SHA256|OAuth|PKCE|WSS|SPA|PWA|APK)\b"),
]

def hash_text(text: str) -> str:
    """Computes normalized SHA-256 hash of text."""
    normalized = " ".join(text.strip().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

class TranslationMemory:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        conn = self._get_connection()
        try:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS translations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source_hash TEXT NOT NULL,
                        source_lang TEXT NOT NULL,
                        target_lang TEXT NOT NULL,
                        source_text TEXT NOT NULL,
                        translated_text TEXT NOT NULL,
                        category TEXT DEFAULT 'general',
                        confidence REAL DEFAULT 1.0,
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL,
                        UNIQUE(source_hash, source_lang, target_lang)
                    )
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_tm_lookup 
                    ON translations(source_hash, source_lang, target_lang)
                """)
        finally:
            conn.close()

    def get_exact(self, text: str, source_lang: str, target_lang: str) -> Optional[str]:
        h = hash_text(text)
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT translated_text FROM translations WHERE source_hash = ? AND source_lang = ? AND target_lang = ?",
                (h, source_lang.lower(), target_lang.lower())
            ).fetchone()
            if row:
                return row["translated_text"]
        finally:
            conn.close()
        return None

    def store(self, source_text: str, translated_text: str, source_lang: str, target_lang: str, category: str = "general") -> None:
        h = hash_text(source_text)
        now = time.time()
        conn = self._get_connection()
        try:
            with conn:
                conn.execute("""
                    INSERT INTO translations (source_hash, source_lang, target_lang, source_text, translated_text, category, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_hash, source_lang, target_lang) DO UPDATE SET
                        translated_text = excluded.translated_text,
                        category = excluded.category,
                        updated_at = excluded.updated_at
                """, (h, source_lang.lower(), target_lang.lower(), source_text, translated_text, category, now, now))
        finally:
            conn.close()

    def seed_initial_glossary(self, glossary_pairs: List[Tuple[str, str, str, str]]) -> int:
        """Seed initial high-quality pairs."""
        count = 0
        now = time.time()
        conn = self._get_connection()
        try:
            with conn:
                for s_text, t_text, s_lang, t_lang in glossary_pairs:
                    h = hash_text(s_text)
                    conn.execute("""
                        INSERT OR IGNORE INTO translations 
                        (source_hash, source_lang, target_lang, source_text, translated_text, category, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, 'glossary', ?, ?)
                    """, (h, s_lang.lower(), t_lang.lower(), s_text, t_text, now, now))
                    count += 1
        finally:
            conn.close()
        return count
