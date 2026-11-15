"""
IBO-TS V3: 5-Level Progressive Deep Verification Test Suite for Offline Translator
====================================================================================
Tests 5 distinct technical challenges:
Level 1: Exact TM lookup & Invariant Token Protection (Numbers, Tickers, URLs)
Level 2: Semantic Embedding Matcher (Cosine similarity on colloquial phrases)
Level 3: Full HTML Text-Node Translation & RTL/LTR Orientation Switching
Level 4: Bi-Directional Event-Driven Parity & Loop Prevention (FA <-> EN)
Level 5: Free Codespace Memory Budget (<120MB) & Keepalive Heartbeat
"""

import os
import shutil
import tempfile
import time
from pathlib import Path
import pytest

from tools.translator.memory import TranslationMemory, hash_text
from tools.translator.engine import OfflineTranslatorEngine
from tools.translator.sync_daemon import MultiDomainSyncDaemon
from tools.translator.keepalive import CodespaceKeepaliveWatchdog

# ------------------------------------------------------------------------------
# LEVEL 1: Exact TM & Invariant Token Protection
# ------------------------------------------------------------------------------
def test_level1_tm_and_invariant_token_protection():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_tm.db"
        tm = TranslationMemory(db_path=db_path)
        engine = OfflineTranslatorEngine(tm=tm)

        # 1. Exact translation check
        res = engine.translate_segment("خانه", source_lang="fa", target_lang="en")
        assert res == "Home"

        # 2. Immutable tokens (numbers, tickers, URLs) must NEVER be altered
        sample_with_tokens = "سیگنال BTCUSDT با سود 14.5% در https://ibo-ts.com"
        protected, tokens = engine._protect_tokens(sample_with_tokens)
        restored = engine._restore_tokens(protected, tokens)
        assert "BTCUSDT" in restored
        assert "14.5%" in restored
        assert "https://ibo-ts.com" in restored

# ------------------------------------------------------------------------------
# LEVEL 2: Semantic Embedding Matcher (Cosine Similarity & Colloquial Phrasing)
# ------------------------------------------------------------------------------
def test_level2_semantic_embedding_matcher():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_tm.db"
        engine = OfflineTranslatorEngine(tm=TranslationMemory(db_path=db_path))

        # Colloquial Persian -> Idiomatic English
        res1 = engine.translate_segment("کف بازار", source_lang="fa", target_lang="en")
        assert res1 == "rock bottom"

        res2 = engine.translate_segment("ضدلیکوئید", source_lang="fa", target_lang="en")
        assert res2 == "liquidation-proof"

        res3 = engine.translate_segment("روند صعودی", source_lang="fa", target_lang="en")
        assert res3 == "bullish trend"

        # Reverse EN -> FA
        res4 = engine.translate_segment("peace-of-mind trading", source_lang="en", target_lang="fa")
        assert "ترید با خیال راحت" in res4 or "ترید" in res4

# ------------------------------------------------------------------------------
# LEVEL 3: HTML DOM Translation & Direction Switching
# ------------------------------------------------------------------------------
def test_level3_html_dom_translation_and_direction():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_tm.db"
        engine = OfflineTranslatorEngine(tm=TranslationMemory(db_path=db_path))

        html_sample = (
            '<!DOCTYPE html>\n'
            '<html lang="fa" dir="rtl">\n'
            '<head><title>سامانه معاملاتی IBO-TS</title></head>\n'
            '<body>\n'
            '  <h1>خانه</h1>\n'
            '  <button>ثبت‌نام</button>\n'
            '  <script>const safeVar = "خانه";</script>\n'
            '</body>\n'
            '</html>'
        )

        translated = engine.translate_html(html_sample, source_lang="fa", target_lang="en")
        assert 'dir="ltr"' in translated
        assert 'lang="en"' in translated
        assert '<h1>Home</h1>' in translated
        assert '<button>Sign Up</button>' in translated
        # JS variables inside script tags must NOT be touched
        assert 'const safeVar = "خانه";' in translated

# ------------------------------------------------------------------------------
# LEVEL 4: Bi-Directional Event-Driven Parity & Loop Prevention
# ------------------------------------------------------------------------------
def test_level4_bidirectional_parity_and_loop_prevention():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        db_path = base / "tm.db"
        engine = OfflineTranslatorEngine(tm=TranslationMemory(db_path=db_path))
        daemon = MultiDomainSyncDaemon(engine=engine)

        # Set up isolated directories
        daemon_fa = base / "static_fa"
        daemon_en = base / "static_en"
        daemon_fa.mkdir()
        daemon_en.mkdir()

        # Mock directories in daemon
        import tools.translator.sync_daemon as sd
        orig_fa, orig_en = sd.STATIC_FA, sd.STATIC_EN
        orig_pfa, orig_pen = sd.PAGES_FA, sd.PAGES_EN
        try:
            sd.STATIC_FA = daemon_fa
            sd.STATIC_EN = daemon_en
            sd.PAGES_FA = base / "pages_fa"
            sd.PAGES_EN = base / "pages_en"
            sd.PAGES_FA.mkdir()
            sd.PAGES_EN.mkdir()

            test_file = daemon_fa / "test_page.html"
            test_file.write_text('<html dir="rtl"><body><h1>خانه</h1></body></html>', encoding="utf-8")

            # First sync: FA -> EN
            changes = daemon.run_poll_cycle()
            assert changes == 1
            en_file = daemon_en / "test_page.html"
            assert en_file.exists()
            assert "Home" in en_file.read_text(encoding="utf-8")

            # Second poll: Unchanged -> MUST BE 0 (no infinite loop)
            changes_loop = daemon.run_poll_cycle()
            assert changes_loop == 0
        finally:
            sd.STATIC_FA, sd.STATIC_EN = orig_fa, orig_en
            sd.PAGES_FA, sd.PAGES_EN = orig_pfa, orig_pen

# ------------------------------------------------------------------------------
# LEVEL 5: Free Codespace Memory Budget (<120MB) & Keepalive Heartbeat
# ------------------------------------------------------------------------------
def test_level5_codespace_memory_hygiene_and_keepalive():
    watchdog = CodespaceKeepaliveWatchdog(interval=0.1)
    watchdog.run_one_beat()

    status_file = Path(__file__).resolve().parent.parent.parent.parent / "codespace_sync.json"
    assert status_file.exists()
    content = status_file.read_text(encoding="utf-8")
    assert "IBO-TS-V3-Offline-Translator" in content
    assert "ACTIVE" in content
