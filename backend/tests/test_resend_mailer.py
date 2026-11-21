# -*- coding: utf-8 -*-
"""Tests for the Resend transactional email transport."""

import json
from unittest.mock import patch, MagicMock

from core import resend_mailer


def test_resend_is_configured(monkeypatch):
    monkeypatch.setattr(resend_mailer, "get_resend_api_key", lambda: "re_test_key_123")
    assert resend_mailer.is_resend_configured() is True


def test_resend_send_success(monkeypatch):
    monkeypatch.setattr(resend_mailer, "get_resend_api_key", lambda: "re_test_key_123")

    fake_response = MagicMock()
    fake_response.read.return_value = json.dumps({"id": "resend_msg_test_001"}).encode("utf-8")
    fake_response.__enter__.return_value = fake_response
    fake_response.__exit__.return_value = False

    with patch("urllib.request.urlopen", return_value=fake_response):
        ok, msg_id = resend_mailer.send_resend_transactional_email(
            to_email="user@example.com",
            subject="Test Subject",
            plain_text="Hello",
            html_text="<b>Hello</b>",
        )
        assert ok is True
        assert msg_id == "resend_msg_test_001"

