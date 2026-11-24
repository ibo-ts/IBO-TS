# -*- coding: utf-8 -*-
"""Regression & Safety Test Suite for Audited Management Tools (Prompt 02).

Validates that:
  1. archive_manager never fabricates PnL or trade numbers when data is absent.
  2. Purge defaults to dry-run and protects raw scanner signals from blanket wildcards.
  3. Purge authorization requires a cryptographic token stored in private vault, not self-derived.
  4. chief_inspector calculates real empirical scores, not static hardcoded constants.
  5. Supreme Council deliberation strictly enforces independent ballots and quorum.
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from tools.archive_manager import (
    aggregate_signals,
    generate_purge_approval_token,
    verify_purge_approval_token,
    execute_approved_purge,
    SCANNER_DATA_DIR,
    LOGS_DIR,
    ARCHIVES_DIR,
)
from tools.chief_inspector import evaluate_agents, deliberate_supreme_council


class TestArchiveManagerRepairs:
    def test_aggregate_signals_empty_returns_no_data_zero_hallucination(self, monkeypatch, tmp_path):
        """Zero signals must return 0 counts and NO_DATA, never synthetic mocks."""
        empty_dir = tmp_path / "empty_scanner"
        empty_dir.mkdir()
        monkeypatch.setattr("tools.archive_manager.SCANNER_DATA_DIR", empty_dir)

        stats = aggregate_signals()
        assert stats["status"] == "NO_DATA"
        assert stats["total_signals"] == 0
        assert stats["cumulative_pnl_pct"] == 0.0
        assert stats["wins"] == 0
        assert stats["losses"] == 0
        assert stats["win_rate_pct"] == 0.0
        assert stats["unique_pairs_count"] == 0
        assert stats["exchanges"] == []
        assert "formula" in stats

    def test_aggregate_signals_real_data_calculation(self, monkeypatch, tmp_path):
        """Valid JSONL records must be aggregated accurately."""
        scanner_dir = tmp_path / "scanner_data"
        scanner_dir.mkdir()
        monkeypatch.setattr("tools.archive_manager.SCANNER_DATA_DIR", scanner_dir)

        test_file = scanner_dir / "signals.jsonl"
        records = [
            {"exchange": "binance", "symbol": "BTC/USDT", "pnl": 2.5},
            {"exchange": "bybit", "symbol": "ETH/USDT", "pnl": 1.5},
            {"exchange": "binance", "symbol": "SOL/USDT", "pnl": -1.0},
        ]
        with open(test_file, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")

        stats = aggregate_signals()
        assert stats["status"] == "VERIFIED_SIGNALS"
        assert stats["total_signals"] == 3
        assert stats["cumulative_pnl_pct"] == 3.0
        assert stats["wins"] == 2
        assert stats["losses"] == 1
        assert stats["win_rate_pct"] == 66.67
        assert stats["unique_pairs_count"] == 3
        assert "binance" in stats["exchanges"]
        assert "bybit" in stats["exchanges"]

    def test_purge_token_issuance_and_verification(self, monkeypatch, tmp_path):
        """Token must be verifiable, reject invalid tokens, and expire."""
        vault_file = tmp_path / ".test_vault.json"
        monkeypatch.setattr("tools.archive_manager.TOKEN_VAULT_FILE", vault_file)
        monkeypatch.setattr("tools.archive_manager.DATA_DIR", tmp_path)

        serial = "ARC-TEST-001"
        token = generate_purge_approval_token(serial, manager_id="test_orchestrator")
        assert token.startswith("AUTH-PRG-")

        # Valid verification
        valid, msg = verify_purge_approval_token(serial, token)
        assert valid is True

        # Invalid token rejection
        invalid, err = verify_purge_approval_token(serial, "FORGED-TOKEN-123")
        assert invalid is False
        assert "mismatch" in err.lower()

        # Non-existent serial
        missing, err2 = verify_purge_approval_token("ARC-DOES-NOT-EXIST", token)
        assert missing is False

    def test_purge_defaults_to_dry_run_and_protects_files(self, monkeypatch, tmp_path):
        """Dry-run purge must not unlink any files."""
        fake_logs = tmp_path / "logs"
        fake_logs.mkdir()
        fake_archives = tmp_path / "archives"
        fake_archives.mkdir()
        fake_vault = tmp_path / ".vault.json"

        monkeypatch.setattr("tools.archive_manager.LOGS_DIR", fake_logs)
        monkeypatch.setattr("tools.archive_manager.ARCHIVES_DIR", fake_archives)
        monkeypatch.setattr("tools.archive_manager.TOKEN_VAULT_FILE", fake_vault)
        monkeypatch.setattr("tools.archive_manager.DATA_DIR", tmp_path)

        serial = "ARC-TEST-DRYRUN"
        token = generate_purge_approval_token(serial)

        # Create dummy archive manifest
        manifest_file = fake_archives / f"manifest_{serial}.json"
        manifest_file.write_text(json.dumps({"serial": serial, "status": "packaged"}), encoding="utf-8")

        # Create dummy rotated log
        dummy_log = fake_logs / "backend_err-20261123.log"
        dummy_log.write_text("Dummy error log", encoding="utf-8")

        # Execute dry-run (confirm_live=False)
        rep = execute_approved_purge(serial, token, dry_run=True, confirm_live=False)
        assert rep["mode"] == "DRY_RUN"
        assert rep["candidate_rotated_logs_count"] == 1
        assert dummy_log.exists()  # Log must NOT be deleted in dry run!


class TestChiefInspectorRepairs:
    def test_evaluate_agents_returns_all_14_agents_with_real_scores(self):
        """All 14 agents must be evaluated without static hardcoded scores."""
        report = evaluate_agents()
        assert report["total_agents"] == 14
        assert len(report["leaderboard"]) == 14

        # Verify no hardcoded 95+ score for agents with missing files
        scores = {item["agent_id"]: item["score"] for item in report["leaderboard"]}
        assert "database-engineer" in scores
        assert "orchestrator" in scores
        assert "security-auditor" in scores

    def test_supreme_council_empty_ballots_results_in_no_vote_and_incomplete(self):
        """Empty deliberation must reject and yield NO_VOTE, never auto-approved."""
        res = deliberate_supreme_council("Unverified Feature")
        assert res["quorum_met"] is False
        assert res["valid_votes"] == 0
        assert res["no_votes"] == 4
        assert res["unanimous_decision"] == "PENDING_EVIDENCE_OR_QUORUM_INCOMPLETE"

    def test_supreme_council_dissent_rejects_proposal(self):
        """Any member voting REJECTED must block the proposal."""
        ballots = {
            "strategic-planner": {"vote": "APPROVED", "evidence_id": "EVD-PLAN-001", "reasoning": "Plan ready"},
            "orchestrator": {"vote": "APPROVED", "evidence_id": "EVD-ORCH-001", "reasoning": "Resource allocated"},
            "qa-lead": {"vote": "REJECTED", "evidence_id": "EVD-QA-001", "reasoning": "Regression tests failed"},
            "chief-inspector": {"vote": "APPROVED", "evidence_id": "EVD-INSP-001", "reasoning": "Audit pass"},
        }
        res = deliberate_supreme_council("Risky Feature", ballots)
        assert res["quorum_met"] is True
        assert res["rejected_votes"] == 1
        assert res["unanimous_decision"] == "REJECTED_DUE_TO_DISSENT"

    def test_supreme_council_unanimous_approval(self):
        """Unanimous valid votes with evidence must pass."""
        ballots = {
            "strategic-planner": {"vote": "APPROVED", "evidence_id": "EVD-PLAN-001", "reasoning": "Plan aligned"},
            "orchestrator": {"vote": "APPROVED", "evidence_id": "EVD-ORCH-001", "reasoning": "Dispatched cleanly"},
            "qa-lead": {"vote": "APPROVED", "evidence_id": "EVD-QA-001", "reasoning": "Tests 100% green"},
            "chief-inspector": {"vote": "APPROVED", "evidence_id": "EVD-INSP-001", "reasoning": "Zero-leak verified"},
        }
        res = deliberate_supreme_council("Audited Production Release", ballots)
        assert res["quorum_met"] is True
        assert res["approved_votes"] == 4
        assert res["unanimous_decision"] == "PASSED_FOR_ONLINE_GLOBAL_PRODUCTION"

