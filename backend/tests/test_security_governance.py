# -*- coding: utf-8 -*-
"""Security Governance, Least Privilege & Anti-Leak Tests (Prompt 08)."""

import re
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class TestSecurityGovernance:
    def test_no_plaintext_telegram_token_in_reports(self):
        """Historical report must not expose plaintext Telegram bot tokens."""
        report_file = REPO_ROOT / "Hermes_IBO-TS_Proposal" / "For_Hermes_Agent_AI" / "logs_report" / "01_HERMES_SETUP_AND_AGENTS_REPORT_FA.md"
        if not report_file.exists():
            pytest.skip("legacy report artifact not present in this workspace")
        content = report_file.read_text(encoding="utf-8")
        assert not re.search(r"\b\d{9,10}:AAG3[a-zA-Z0-9_-]+\b", content), "Plaintext Telegram bot token found in report!"
        assert "REDACTED" in content

    def test_gitignore_protects_env_files(self):
        """.gitignore must exclude all sensitive .env configurations."""
        gitignore = REPO_ROOT / ".gitignore"
        assert gitignore.exists()
        content = gitignore.read_text(encoding="utf-8")
        assert ".env" in content

    def test_admin_gateway_is_stealth_in_public_frontends(self):
        """Client-facing files must not link to or advertise /admin."""
        frontend_src = REPO_ROOT / "frontend"
        if frontend_src.exists():
            for js_file in frontend_src.rglob("*.tsx"):
                content = js_file.read_text(encoding="utf-8", errors="ignore")
                assert "ibo-ts.ir/admin" not in content

        # Check robots.txt Disallow
        robots_file = REPO_ROOT / "backend" / "static" / "robots.txt"
        assert robots_file.exists()
        content = robots_file.read_text(encoding="utf-8")
        assert "Disallow: /admin" in content
        assert "Disallow: /admin/" in content

