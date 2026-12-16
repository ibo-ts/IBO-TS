# -*- coding: utf-8 -*-
"""Test suite for IBO-TS Hourly Pulse System Reporter.

Validates the automated hourly Telegram report daemon with:
- Percentage-based email quota telemetry for dual domains
- Database health and size metrics
- Scanner signal detection status
- GA4/SEO telemetry verification
- Team metadata and debugger level reporting
"""

import json
import time
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from core.system_reporter import (
    generate_system_stats_report,
    format_hourly_pulse_message,
    send_hourly_telegram_report,
    get_super_agent_intelligence_history,
    _load_pulse_state,
    _save_pulse_state,
    PULSE_STATE_FILE,
)
from core.email_quota_manager import EmailQuotaManager


@pytest.fixture
def temp_quota_file(tmp_path):
    """Provide a temporary quota file for isolated testing."""
    return tmp_path / "test_quota.json"


@pytest.fixture
def temp_pulse_state(tmp_path, monkeypatch):
    """Redirect pulse state file to temp location."""
    temp_file = tmp_path / "system_pulse.json"
    monkeypatch.setattr("core.system_reporter.PULSE_STATE_FILE", temp_file)
    # Clear any existing state
    if temp_file.exists():
        temp_file.unlink()
    return temp_file


class TestSystemReporterCore:
    """Core functionality tests for system reporter."""

    def test_generate_system_stats_report_structure(self, temp_quota_file, monkeypatch):
        """Verify report contains all required top-level sections."""
        # Patch quota manager to use temp file
        monkeypatch.setattr(
            "core.system_reporter.quota_manager",
            EmailQuotaManager(quota_file=temp_quota_file),
        )

        report = generate_system_stats_report()

        # Required top-level keys
        required_keys = [
            "timestamp",
            "report_time_fa",
            "database",
            "scanner",
            "email_telemetry",
            "ga4_telemetry",
            "affiliate_desk",
            "team_meta",
        ]
        for key in required_keys:
            assert key in report, f"Missing required key: {key}"

    def test_database_health_metrics(self, temp_quota_file, monkeypatch):
        """Verify database status and size are reported."""
        monkeypatch.setattr(
            "core.system_reporter.quota_manager",
            EmailQuotaManager(quota_file=temp_quota_file),
        )

        report = generate_system_stats_report()
        db = report["database"]

        assert "status" in db
        assert db["status"] in ("healthy", "uninitialized")
        assert "size_kb" in db
        assert isinstance(db["size_kb"], (int, float))
        assert db["size_kb"] >= 0

    def test_scanner_status_metrics(self, temp_quota_file, monkeypatch):
        """Verify scanner signal count is reported."""
        monkeypatch.setattr(
            "core.system_reporter.quota_manager",
            EmailQuotaManager(quota_file=temp_quota_file),
        )

        report = generate_system_stats_report()
        scanner = report["scanner"]

        assert "status" in scanner
        assert scanner["status"] in ("active", "idle")
        assert "signals_detected_total" in scanner
        assert isinstance(scanner["signals_detected_total"], int)
        assert scanner["signals_detected_total"] >= 0

    def test_email_telemetry_dual_domain_percentages(self, temp_quota_file, monkeypatch):
        """Verify both domains have percentage metrics."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        # Set some test data
        state = mgr._load_state()
        state["accounts"]["ir"]["daily_sent"] = 45
        state["accounts"]["ir"]["monthly_sent"] = 1500
        state["accounts"]["com"]["daily_sent"] = 30
        state["accounts"]["com"]["monthly_sent"] = 1000
        mgr._save_state(state)

        report = generate_system_stats_report()
        email = report["email_telemetry"]
        accounts = email["accounts"]

        # Both domains present
        assert "ir" in accounts
        assert "com" in accounts

        # Percentage fields exist and are numeric
        for domain in ("ir", "com"):
            acc = accounts[domain]
            assert "daily_pct" in acc
            assert "monthly_pct" in acc
            assert "burn_rate_per_hour" in acc
            assert "hours_until_exhaustion" in acc
            assert "is_throttled" in acc
            assert isinstance(acc["daily_pct"], (int, float))
            assert isinstance(acc["monthly_pct"], (int, float))
            assert 0 <= acc["daily_pct"] <= 100
            assert 0 <= acc["monthly_pct"] <= 100

    def test_ga4_telemetry_both_domains(self, temp_quota_file, monkeypatch):
        """Verify GA4 measurement IDs for both domains."""
        monkeypatch.setattr(
            "core.system_reporter.quota_manager",
            EmailQuotaManager(quota_file=temp_quota_file),
        )

        report = generate_system_stats_report()
        ga4 = report["ga4_telemetry"]

        assert "ir" in ga4
        assert "com" in ga4
        for domain in ("ir", "com"):
            assert "measurement_id" in ga4[domain]
            assert "gtm" in ga4[domain]
            assert "status" in ga4[domain]

    def test_affiliate_desk_info(self, temp_quota_file, monkeypatch):
        """Verify affiliate desk configuration is reported."""
        monkeypatch.setattr(
            "core.system_reporter.quota_manager",
            EmailQuotaManager(quota_file=temp_quota_file),
        )

        report = generate_system_stats_report()
        affiliate = report["affiliate_desk"]

        assert "commission_rate" in affiliate
        assert "pwa_access" in affiliate
        assert "global_apk" in affiliate
        assert "store_isolation" in affiliate
        assert "15%" in affiliate["commission_rate"]

    def test_team_metadata(self, temp_quota_file, monkeypatch):
        """Verify team metadata and debugger level."""
        monkeypatch.setattr(
            "core.system_reporter.quota_manager",
            EmailQuotaManager(quota_file=temp_quota_file),
        )

        report = generate_system_stats_report()
        team = report["team_meta"]

        assert "squad_name" in team
        assert "active_mode" in team
        assert "hardcore_debugger_level" in team
        assert "5x" in team["hardcore_debugger_level"]


class TestHourlyPulseMessageFormatting:
    """Tests for Telegram message formatting."""

    def test_format_contains_percentage_indicators(self, temp_quota_file, monkeypatch):
        """Verify formatted message contains % symbols for all metrics."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        report = generate_system_stats_report()
        msg = format_hourly_pulse_message(report)

        # Must contain percentage indicators
        assert "%" in msg
        # Must reference both domain quota labels
        assert "Resend (.ir/.com)" in msg
        # Must contain Persian team reference
        assert "تیم مهندسی" in msg
        # Must contain database and scanner references
        assert "دیتابیس" in msg
        assert "اسکنر" in msg

    def test_format_includes_exact_numbers(self, temp_quota_file, monkeypatch):
        """Verify formatted message includes exact quota numbers."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        # Set known values
        state = mgr._load_state()
        state["accounts"]["ir"]["daily_sent"] = 42
        state["accounts"]["ir"]["daily_limit"] = 100
        state["accounts"]["com"]["daily_sent"] = 58
        state["accounts"]["com"]["daily_limit"] = 100
        mgr._save_state(state)

        report = generate_system_stats_report()
        msg = format_hourly_pulse_message(report)

        # Verify exact numbers appear in message
        assert "42/100" in msg
        assert "58/100" in msg
        assert "42.0%" in msg or "42%" in msg
        assert "58.0%" in msg or "58%" in msg

    def test_format_includes_burn_rate_and_hours_left(self, temp_quota_file, monkeypatch):
        """Verify burn rate and exhaustion estimates are formatted."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        # Simulate recent sends for burn rate calculation
        now = time.time()
        state = mgr._load_state()
        state["accounts"]["ir"]["daily_sent"] = 50
        state["accounts"]["ir"]["recent_sends"] = [now - i * 60 for i in range(20)]  # 20 in last 20 min
        mgr._save_state(state)

        report = generate_system_stats_report()
        msg = format_hourly_pulse_message(report)

        assert "ایمیل/ساعت" in msg
        assert "نرخ مصرف" in msg or "سرعت" in msg


class TestHourlyPulseDispatch:
    """Tests for hourly pulse dispatch logic."""

    def test_send_hourly_pulse_report_force(self, temp_quota_file, temp_pulse_state, monkeypatch):
        """Verify forced dispatch sends report and updates state."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        # Mock Telegram notification
        telegram_sent = []

        def mock_notify(text, reply_markup=None):
            telegram_sent.append(text)
            return True

        monkeypatch.setattr("core.system_reporter.notify_admin_telegram", mock_notify)

        # Force send
        result = send_hourly_telegram_report(force=True)

        assert result is True
        assert len(telegram_sent) == 1
        assert "گزارش ساعتی پالس سیستم" in telegram_sent[0]

        # Verify state was updated
        state = _load_pulse_state()
        assert "last_pulse_timestamp" in state
        assert "last_pulse_time_iso" in state

    def test_send_hourly_pulse_respects_interval(self, temp_quota_file, temp_pulse_state, monkeypatch):
        """Verify non-forced dispatch respects 1-hour interval."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        # Pre-populate state with recent pulse
        _save_pulse_state({"last_pulse_timestamp": time.time()})

        telegram_sent = []

        def mock_notify(text, reply_markup=None):
            telegram_sent.append(text)
            return True

        monkeypatch.setattr("core.system_reporter.notify_admin_telegram", mock_notify)

        # Should NOT send (interval not passed)
        result = send_hourly_telegram_report(force=False)

        assert result is False
        assert len(telegram_sent) == 0

    def test_send_hourly_pulse_after_interval(self, temp_quota_file, temp_pulse_state, monkeypatch):
        """Verify dispatch works after interval has passed."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        # Pre-populate state with OLD pulse (2 hours ago)
        _save_pulse_state({"last_pulse_timestamp": time.time() - 7200})

        telegram_sent = []

        def mock_notify(text, reply_markup=None):
            telegram_sent.append(text)
            return True

        monkeypatch.setattr("core.system_reporter.notify_admin_telegram", mock_notify)

        # Should send (interval passed)
        result = send_hourly_telegram_report(force=False)

        assert result is True
        assert len(telegram_sent) == 1


class TestPulseStatePersistence:
    """Tests for pulse state file persistence."""

    def test_state_save_and_load(self, temp_pulse_state):
        """Verify state can be saved and loaded correctly."""
        test_state = {
            "last_pulse_timestamp": 1234567890.0,
            "last_pulse_time_iso": "2024-01-01T00:00:00+00:00",
        }
        _save_pulse_state(test_state)

        loaded = _load_pulse_state()
        assert loaded["last_pulse_timestamp"] == test_state["last_pulse_timestamp"]
        assert loaded["last_pulse_time_iso"] == test_state["last_pulse_time_iso"]

    def test_load_missing_state_returns_empty(self, tmp_path, monkeypatch):
        """Verify loading non-existent state returns empty dict."""
        temp_file = tmp_path / "nonexistent.json"
        monkeypatch.setattr("core.system_reporter.PULSE_STATE_FILE", temp_file)

        loaded = _load_pulse_state()
        assert loaded == {}


class TestEmailQuotaManagerIntegration:
    """Integration tests with EmailQuotaManager for pulse reporting."""

    def test_quota_manager_format_pulse_message(self, temp_quota_file):
        """Verify quota manager's format_pulse_message works."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)

        # Add some test data
        state = mgr._load_state()
        state["accounts"]["ir"]["daily_sent"] = 25
        state["accounts"]["com"]["daily_sent"] = 75
        mgr._save_state(state)

        msg = mgr.format_pulse_message()

        assert "گزارش پالس مصرف و سهمیه ایمیل" in msg
        assert "ibo-ts.ir" in msg
        assert "ibo-ts.com" in msg
        assert "%" in msg
        assert "25" in msg
        assert "75" in msg

    def test_detailed_report_includes_all_fields(self, temp_quota_file):
        """Verify get_detailed_report includes all required fields."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)

        report = mgr.get_detailed_report()

        assert "timestamp" in report
        assert "daily_reset" in report
        assert "monthly_reset" in report
        assert "accounts" in report
        assert "ir" in report["accounts"]
        assert "com" in report["accounts"]

        for acc_name in ("ir", "com"):
            acc = report["accounts"][acc_name]
            required_fields = [
                "account",
                "domain",
                "daily_sent",
                "daily_limit",
                "daily_pct",
                "monthly_sent",
                "monthly_limit",
                "monthly_pct",
                "remaining_daily",
                "burn_rate_per_hour",
                "hours_until_exhaustion",
                "is_throttled",
            ]
            for field in required_fields:
                assert field in acc, f"Missing field {field} in {acc_name}"


class TestEdgeCases:
    """Edge case and error handling tests."""

    def test_format_handles_missing_email_data(self, monkeypatch):
        """Verify formatting handles missing email telemetry gracefully."""
        # Create a minimal report without email data
        minimal_report = {
            "timestamp": "2024-01-01T00:00:00+00:00",
            "report_time_fa": "2024-01-01 00:00:00 UTC",
            "database": {"status": "healthy", "size_kb": 100.0},
            "scanner": {"status": "active", "signals_detected_total": 0},
            "email_telemetry": {"accounts": {}},
            "ga4_telemetry": {},
            "affiliate_desk": {},
            "team_meta": {},
        }

        msg = format_hourly_pulse_message(minimal_report)

        # Should not crash, should still produce a message
        assert "گزارش ساعتی پالس سیستم" in msg
        assert "دیتابیس" in msg

    def test_notify_admin_telegram_failure_handling(self, temp_quota_file, temp_pulse_state, monkeypatch):
        """Verify graceful handling when Telegram notification fails."""
        mgr = EmailQuotaManager(quota_file=temp_quota_file)
        monkeypatch.setattr("core.system_reporter.quota_manager", mgr)

        def mock_notify_fail(text, reply_markup=None):
            return False  # Simulate failure

        monkeypatch.setattr("core.system_reporter.notify_admin_telegram", mock_notify_fail)

        result = send_hourly_telegram_report(force=True)

        # Should return False but not crash
        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])