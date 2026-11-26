# -*- coding: utf-8 -*-
"""Automated Validation Tests for Multi-Agent Registry and Cross-References (Prompt 03)."""

import json
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
from tools.validate_agent_registry import validate_registry, REGISTRY_FILE, SPECS_DIR


class TestAgentRegistry:
    def test_registry_file_exists_and_is_valid_json(self):
        assert REGISTRY_FILE.exists(), f"Missing {REGISTRY_FILE}"
        data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        assert "agents" in data
        assert "governing_council" in data
        assert "taxonomy" in data

    def test_all_15_agents_registered_with_triad_packages(self):
        result = validate_registry()
        assert result["valid"] is True
        assert result["total_agents"] == 15
        assert result["errors_count"] == 0

    def test_supreme_council_membership_and_quorum(self):
        result = validate_registry()
        assert result["council_quorum_required"] == 4
        expected_council = ["chief-inspector", "orchestrator", "qa-lead", "strategic-planner"]
        assert sorted(result["council_members"]) == sorted(expected_council)

    def test_agent_specs_readme_matches_roster(self):
        readme_file = SPECS_DIR / "README.md"
        assert readme_file.exists()
        content = readme_file.read_text(encoding="utf-8")
        assert "15-Agent Enterprise Roster" in content
        assert "telegram-super-agent" in content
        # Ensure outdated mock string is gone
        assert "+1920% PnL" not in content

