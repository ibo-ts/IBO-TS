# -*- coding: utf-8 -*-
"""IBO-TS 5-Level Hardcore Debugger Test Suite.

Enforces rigorous validation across 5 hardening levels:
  - Level 1: Standard Payload & JSON Structure
  - Level 2: Strict Dual-Domain Invariant (FA/RTL vs EN/LTR)
  - Level 3: Fault Tolerance & HTTP 429 Rate-Limit Throttling
  - Level 4: Dynamic Auto-Switching Under Limit Exhaustion
  - Level 5x: Extra Hardest Stress & Velocity Burn-Rate Alarm ('بدو بیا علی خانی')
"""

import json
import time
import urllib.error
from unittest.mock import patch, MagicMock

import pytest

from core import resend_mailer
from core.email_quota_manager import EmailQuotaManager
from core.system_reporter import generate_system_stats_report, format_hourly_pulse_message


# ==============================================================================
# LEVEL 1: Standard Payload & Syntax Verification
# ==============================================================================

def test_level_1_standard_payload_and_quota_increment(tmp_path, monkeypatch):
    """Level 1: Verifies standard payload formatting and quota increment."""
    quota_file = tmp_path / "test_quota_l1.json"
    mgr = EmailQuotaManager(quota_file=quota_file)
    monkeypatch.setattr(resend_mailer, "quota_manager", mgr)
    monkeypatch.setattr(resend_mailer, "get_resend_api_key", lambda *a, **k: "re_mock_key_lvl1")

    fake_resp = MagicMock()
    fake_resp.read.return_value = json.dumps({"id": "resend_msg_lvl1_ok"}).encode("utf-8")
    fake_resp.status = 200
    fake_resp.__enter__.return_value = fake_resp
    fake_resp.__exit__.return_value = False

    with patch("urllib.request.urlopen", return_value=fake_resp) as mock_urlopen:
        ok, msg_id = resend_mailer.send_resend_transactional_email(
            to_email="trader@ibo-ts.ir",
            subject="تست استاندارد سطح ۱",
            plain_text="متن تست فارسی",
            html_text="<p>متن تست فارسی</p>",
            from_address="auth@ibo-ts.ir",
        )

        assert ok is True
        assert msg_id == "resend_msg_lvl1_ok"
        mock_urlopen.assert_called_once()
        req = mock_urlopen.call_args[0][0]
        assert req.headers["Authorization"] == "Bearer re_mock_key_lvl1"

        # Verify quota increment
        stats = mgr.get_account_stats("ir")
        assert stats["daily_sent"] == 1
        assert stats["monthly_sent"] == 1
        assert stats["daily_pct"] == 1.0


# ==============================================================================
# LEVEL 2: Strict Dual-Domain Invariant (FA/RTL vs EN/LTR)
# ==============================================================================

def test_level_2_strict_dual_domain_routing(tmp_path, monkeypatch):
    """Level 2: Verifies strict domain and language isolation."""
    quota_file = tmp_path / "test_quota_l2.json"
    mgr = EmailQuotaManager(quota_file=quota_file)
    monkeypatch.setattr(resend_mailer, "quota_manager", mgr)

    monkeypatch.setenv("RESEND_API_KEY_IR", "re_key_iran_test")
    monkeypatch.setenv("RESEND_API_KEY_COM", "re_key_global_test")

    captured_requests = []

    def fake_urlopen(req, timeout=15):
        captured_requests.append(req)
        fake_resp = MagicMock()
        fake_resp.read.return_value = json.dumps({"id": "msg_lvl2"}).encode("utf-8")
        fake_resp.status = 200
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.__exit__.return_value = False
        return fake_resp

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        # 1. Send Iran domain email
        ok_ir, _ = resend_mailer.send_resend_transactional_email(
            to_email="user_fa@test.com",
            subject="کد تأیید ورود",
            plain_text="کد ورود",
            html_text="<div dir='rtl'>کد تأیید</div>",
            from_address="auth@ibo-ts.ir",
        )
        assert ok_ir is True
        req_ir = captured_requests[0]
        assert req_ir.headers["Authorization"] == "Bearer re_key_iran_test"
        payload_ir = json.loads(req_ir.data.decode("utf-8"))
        assert "auth@ibo-ts.ir" in payload_ir["from"]

        # 2. Send Global domain email
        ok_com, _ = resend_mailer.send_resend_transactional_email(
            to_email="user_en@test.com",
            subject="Verification Code",
            plain_text="Your code",
            html_text="<div dir='ltr'>Your OTP Code</div>",
            from_address="auth@ibo-ts.com",
        )
        assert ok_com is True
        req_com = captured_requests[1]
        assert req_com.headers["Authorization"] == "Bearer re_key_global_test"
        payload_com = json.loads(req_com.data.decode("utf-8"))
        assert "auth@ibo-ts.com" in payload_com["from"]


# ==============================================================================
# LEVEL 3: Fault Tolerance & HTTP 429 Rate-Limit Throttling
# ==============================================================================

def test_level_3_http_429_throttling_and_exception_containment(tmp_path, monkeypatch):
    """Level 3: Tests HTTP 429 rate limit backoff and error handling without crash."""
    quota_file = tmp_path / "test_quota_l3.json"
    mgr = EmailQuotaManager(quota_file=quota_file)
    monkeypatch.setattr(resend_mailer, "quota_manager", mgr)

    # Simulate HTTP 429 error
    http_err_429 = urllib.error.HTTPError(
        url="https://api.resend.com/emails",
        code=429,
        msg="Too Many Requests",
        hdrs={},
        fp=MagicMock(read=lambda: b'{"statusCode":429,"message":"Rate limit exceeded"}'),
    )

    with patch("urllib.request.urlopen", side_effect=http_err_429):
        ok, err_msg = resend_mailer.send_resend_transactional_email(
            to_email="test@example.com",
            subject="Rate test",
            plain_text="Test",
            html_text="<p>Test</p>",
            from_address="auth@ibo-ts.ir",
        )
        assert ok is False
        assert "429" in err_msg

        # Ensure account is throttled
        stats = mgr.get_account_stats("ir")
        assert stats["is_throttled"] is True
        assert mgr.can_send("ir") is False


# ==============================================================================
# LEVEL 4: Dynamic Auto-Switching Under Limit Exhaustion
# ==============================================================================

def test_level_4_dynamic_autoswitch_on_exhaustion(tmp_path, monkeypatch):
    """Level 4: When primary reaches threshold, auto-switch seamlessly to secondary."""
    quota_file = tmp_path / "test_quota_l4.json"
    mgr = EmailQuotaManager(quota_file=quota_file)
    monkeypatch.setattr(resend_mailer, "quota_manager", mgr)

    monkeypatch.setenv("RESEND_API_KEY_IR", "re_key_ir_primary")
    monkeypatch.setenv("RESEND_API_KEY_COM", "re_key_com_backup")

    # Artificially set IR daily usage to 95/100 (95%)
    state = mgr._load_state()
    state["accounts"]["ir"]["daily_sent"] = 95
    mgr._save_state(state)

    # Resolution should automatically trigger auto-switch
    acc_name, key, from_addr, is_switched = mgr.resolve_sending_credentials("ibo-ts.ir")
    assert is_switched is True
    assert acc_name == "com"
    assert key == "re_key_com_backup"
    assert from_addr == "auth@ibo-ts.com"

    # Now verify dispatch actually delivers via the switched backup key
    fake_resp = MagicMock()
    fake_resp.read.return_value = json.dumps({"id": "switched_msg_999"}).encode("utf-8")
    fake_resp.status = 200
    fake_resp.__enter__.return_value = fake_resp
    fake_resp.__exit__.return_value = False

    with patch("urllib.request.urlopen", return_value=fake_resp) as mock_url:
        ok, msg_id = resend_mailer.send_resend_transactional_email(
            to_email="user@test.com",
            subject="Auto Switch Test",
            plain_text="Text",
            html_text="<p>Switched</p>",
            from_address="auth@ibo-ts.ir",
        )
        assert ok is True
        assert msg_id == "switched_msg_999"
        req = mock_url.call_args[0][0]
        assert req.headers["Authorization"] == "Bearer re_key_com_backup"


# ==============================================================================
# LEVEL 5x: Extra Hardest Stress & Velocity Burn-Rate Alarm ('بدو بیا علی خانی')
# ==============================================================================

def test_level_5x_burn_rate_velocity_alarm_trigger(tmp_path, monkeypatch):
    """Level 5x: High-velocity burst triggers emergency Telegram alert with exact %."""
    quota_file = tmp_path / "test_quota_l5x.json"
    mgr = EmailQuotaManager(quota_file=quota_file)
    monkeypatch.setattr(resend_mailer, "quota_manager", mgr)

    telegram_alerts_sent = []

    def mock_notify_admin(msg, reply_markup=None):
        telegram_alerts_sent.append(msg)
        return True

    monkeypatch.setattr("core.email_service.notify_admin_telegram", mock_notify_admin)

    # Simulate 85 sends in the last 15 minutes (burn rate = 85 emails/hr, 85% quota consumed)
    now = time.time()
    state = mgr._load_state()
    state["accounts"]["ir"]["daily_sent"] = 85
    state["accounts"]["ir"]["recent_sends"] = [now - (i * 10) for i in range(85)]
    mgr._save_state(state)

    # Record 1 more send to trigger velocity calculation
    mgr.record_send(
        account_name="ir",
        to_email="trader@burst.com",
        success=True,
        status_code=200,
        response_id="burst_msg_001",
    )

    stats = mgr.get_account_stats("ir")
    assert stats["daily_pct"] == 86.0
    assert stats["burn_rate_per_hour"] >= 10
    assert stats["hours_until_exhaustion"] <= 2.5

    # Verify Emergency Telegram Alert was triggered with the designated catchphrase
    assert len(telegram_alerts_sent) >= 1
    found_alarm = any("بدو بیا علی خانی" in alert for alert in telegram_alerts_sent)
    assert found_alarm, f"Expected emergency alert not found in: {telegram_alerts_sent}"

    # Verify hourly pulse report generation includes % indicators
    report = generate_system_stats_report()
    assert "email_telemetry" in report
    msg = format_hourly_pulse_message(report)
    assert "%" in msg
    assert "بچه‌های تیم" in msg
    assert "ibo-ts.ir" in msg
    assert "ibo-ts.com" in msg
