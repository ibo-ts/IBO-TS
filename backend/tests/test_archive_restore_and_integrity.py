# -*- coding: utf-8 -*-
"""Archive Packaging, Checksum Verification and Test Restore Integrity (Prompt 10)."""

import hashlib
import json
import zipfile
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
from tools.archive_manager import calculate_sha256, package_archive, safe_sqlite_snapshot


class TestArchiveIntegrityAndRestore:
    def test_checksum_calculation_accuracy(self, tmp_path):
        sample_file = tmp_path / "sample.txt"
        content = b"IBO-TS Zero Hallucination Archive Test Payload 2026"
        sample_file.write_bytes(content)

        expected_sha = hashlib.sha256(content).hexdigest()
        actual_sha = calculate_sha256(sample_file)
        assert actual_sha == expected_sha

    def test_archive_manifest_and_restore_simulation(self, monkeypatch, tmp_path):
        """Simulates packaging, checksum verification, and test restore."""
        fake_data = tmp_path / "data"
        fake_data.mkdir()
        fake_archives = tmp_path / "archives"
        fake_archives.mkdir()
        fake_logs = tmp_path / "logs"
        fake_logs.mkdir()
        fake_scanner = tmp_path / "scanner_data"
        fake_scanner.mkdir()

        monkeypatch.setattr("tools.archive_manager.DATA_DIR", fake_data)
        monkeypatch.setattr("tools.archive_manager.ARCHIVES_DIR", fake_archives)
        monkeypatch.setattr("tools.archive_manager.LOGS_DIR", fake_logs)
        monkeypatch.setattr("tools.archive_manager.SCANNER_DATA_DIR", fake_scanner)

        # Create sample files
        test_log = fake_logs / "backend_err-20261123.log"
        test_log.write_text("Test error log data", encoding="utf-8")

        test_signal = fake_scanner / "signals.jsonl"
        test_signal.write_text('{"exchange": "binance", "symbol": "BTC/USDT", "pnl": 1.5}\n', encoding="utf-8")

        # Execute package
        manifest = package_archive()
        archive_path = Path(manifest["archive_path"])
        assert archive_path.exists()
        assert manifest["sha256"] == calculate_sha256(archive_path)

        # Test Restore into isolated target directory
        restore_dir = tmp_path / "restore_target"
        restore_dir.mkdir()

        with zipfile.ZipFile(archive_path, "r") as zipf:
            zipf.extractall(restore_dir)

        # Verify restored manifest matches
        restored_manifest = json.loads((restore_dir / "ARCHIVE_MANIFEST.json").read_text(encoding="utf-8"))
        assert restored_manifest["serial"] == manifest["serial"]

        # Verify restored signal file checksum matches
        restored_signal = restore_dir / "scanner_data" / "signals.jsonl"
        assert restored_signal.exists()
        assert calculate_sha256(restored_signal) == calculate_sha256(test_signal)

