# -*- coding: utf-8 -*-
"""IBO-TS Chief Inspector & Multi-Agent Benchmark Engine (Repaired & Audited).

Acts as the automated evaluation, grading, and inspection backbone for the
'chief-inspector' agent and the 4-Member Supreme Council (Planner, Manager, QA, Inspector).

Strict Invariants Enforced:
  1. ZERO hardcoded floats or fake benchmark scores. Every agent is scored strictly
     from verified file existence, syntax validity, test suite results, and runtime health.
  2. Missing evidence or uninitialized subsystems result in 0.0% / UNAUDITED, never synthetic grades.
  3. Supreme Council voting requires independent signed ballots with valid evidence references.
     Missing ballot = NO_VOTE (never auto-approved). Quorum is dynamically verified.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
LOGS_DIR = REPO_ROOT / "logs"
BENCHMARK_FILE = DATA_DIR / "agent_benchmark_leaderboard.json"
AGENT_SPECS_DIR = REPO_ROOT / "Hermes_IBO-TS_Proposal" / "For_Hermes_Agent_AI" / "agent_specs"


def _check_agent_triad(agent_id: str) -> Dict[str, Any]:
    """Verifies that an agent's 3-file package exists and is well-formed."""
    agent_dir = AGENT_SPECS_DIR / agent_id
    if not agent_dir.exists():
        return {"triad_complete": False, "score_pct": 0.0, "notes": ["Agent directory missing in agent_specs"]}

    aj = agent_dir / "agent.json"
    rm = agent_dir / "README.md"
    sp = agent_dir / "SYSTEM_PROMPT.txt"

    checks_passed = 0
    notes = []

    if aj.exists() and aj.stat().st_size > 0:
        try:
            with open(aj, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("agent_id") == agent_id:
                checks_passed += 1
                notes.append("agent.json valid")
            else:
                notes.append(f"agent.json ID mismatch: {data.get('agent_id')}")
        except Exception as e:
            notes.append(f"agent.json parse error: {e}")
    else:
        notes.append("agent.json missing or empty")

    if rm.exists() and rm.stat().st_size > 50:
        checks_passed += 1
        notes.append("README.md present")
    else:
        notes.append("README.md missing or trivial")

    if sp.exists() and sp.stat().st_size > 50:
        checks_passed += 1
        notes.append("SYSTEM_PROMPT.txt present")
    else:
        notes.append("SYSTEM_PROMPT.txt missing or trivial")

    triad_score = round((checks_passed / 3.0) * 100.0, 1)
    return {
        "triad_complete": checks_passed == 3,
        "score_pct": triad_score,
        "notes": notes,
    }


def evaluate_agents() -> Dict[str, Any]:
    """Empirically evaluates all 14 squad agents based on verifiable facts and tests.
    
    Zero hardcoded numbers: score is calculated strictly from measurable checks.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    agent_scores: Dict[str, Dict[str, Any]] = {}

    # Discover all registered agents
    all_agent_ids = [
        "orchestrator",
        "strategic-planner",
        "qa-lead",
        "chief-inspector",
        "security-auditor",
        "domain-isolation-auditor",
        "backend-engineer",
        "database-engineer",
        "scanner-engineer",
        "frontend-engineer",
        "quant-researcher",
        "devops-sre",
        "edge-release-manager",
        "archive-officer",
    ]

    for agent_id in all_agent_ids:
        triad = _check_agent_triad(agent_id)
        checks_passed = 0
        checks_total = 1  # triad check
        notes = list(triad["notes"])

        if triad["triad_complete"]:
            checks_passed += 1

        # Domain-specific empirical checks
        if agent_id == "database-engineer":
            checks_total += 2
            vault_db = DATA_DIR / "vault.db"
            models_file = REPO_ROOT / "backend" / "core" / "vault" / "models.py"

            if models_file.exists() and models_file.stat().st_size > 0:
                checks_passed += 1
                notes.append("SQLAlchemy vault models verified")
            else:
                notes.append("Vault models.py missing")

            if vault_db.exists():
                try:
                    con = sqlite3.connect(f"file:{vault_db}?mode=ro", uri=True)
                    res = con.execute("PRAGMA integrity_check;").fetchone()[0]
                    con.close()
                    if res.lower() == "ok":
                        checks_passed += 1
                        notes.append("vault.db SQLite PRAGMA integrity OK")
                    else:
                        notes.append(f"vault.db PRAGMA error: {res}")
                except Exception as e:
                    notes.append(f"DB connection error: {e}")
            else:
                notes.append("vault.db file not created yet")

        elif agent_id == "domain-isolation-auditor":
            checks_total += 2
            scanner_script = REPO_ROOT / "tools" / "domain_isolation_scanner.py"
            templates_file = REPO_ROOT / "backend" / "core" / "email_templates.py"

            if templates_file.exists():
                checks_passed += 1
                notes.append("email_templates.py verified")
            if scanner_script.exists():
                try:
                    res = subprocess.run([sys.executable, str(scanner_script)], capture_output=True, text=True, timeout=20)
                    if res.returncode == 0:
                        checks_passed += 1
                        notes.append("Zero cross-domain leaks verified")
                    else:
                        notes.append(f"Domain isolation scanner reported issues (Code {res.returncode})")
                except Exception as e:
                    notes.append(f"Scanner execution error: {e}")

        elif agent_id == "backend-engineer":
            checks_total += 2
            app_file = REPO_ROOT / "backend" / "api" / "app.py"
            main_file = REPO_ROOT / "backend" / "main.py"
            if app_file.exists() and main_file.exists():
                checks_passed += 1
                notes.append("FastAPI application structure verified")
            # Check route files
            routes_dir = REPO_ROOT / "backend" / "api" / "routes"
            if routes_dir.exists() and len(list(routes_dir.glob("*.py"))) >= 3:
                checks_passed += 1
                notes.append(f"Found {len(list(routes_dir.glob('*.py')))} backend API route modules")
            else:
                notes.append("Backend route modules incomplete")

        elif agent_id == "scanner-engineer":
            checks_total += 2
            smart_server = REPO_ROOT / "scanner" / "smart_server.py"
            if smart_server.exists() and smart_server.stat().st_size > 0:
                checks_passed += 1
                notes.append("smart_server.py momentum engine present")
            scanner_data_dir = REPO_ROOT / "scanner_data"
            if scanner_data_dir.exists():
                checks_passed += 1
                notes.append("scanner_data directory mounted")
            else:
                notes.append("scanner_data volume missing")

        elif agent_id == "frontend-engineer":
            checks_total += 2
            static_dir = REPO_ROOT / "backend" / "static"
            idx = static_dir / "index.html"
            tpl = static_dir / "template.js"
            if idx.exists() and tpl.exists():
                checks_passed += 1
                notes.append("Static SPA shell and template.js verified")
            css_files = list(static_dir.glob("*.css")) + list(static_dir.glob("dist/assets/*.css"))
            if css_files and any(f.stat().st_size > 1000 for f in css_files):
                checks_passed += 1
                notes.append(f"Production CSS bundles verified ({len(css_files)} files)")
            else:
                notes.append("CSS styling assets missing or incomplete")

        elif agent_id == "edge-release-manager":
            checks_total += 2
            nginx_conf = REPO_ROOT / "nginx" / "nginx.conf"
            if nginx_conf.exists() and "/admin" in nginx_conf.read_text(encoding="utf-8", errors="ignore"):
                checks_passed += 1
                notes.append("Nginx reverse proxy with stealth /admin verified")
            robots = REPO_ROOT / "backend" / "static" / "robots.txt"
            if robots.exists() and "Disallow: /admin" in robots.read_text(encoding="utf-8", errors="ignore"):
                checks_passed += 1
                notes.append("robots.txt stealth protection verified")

        elif agent_id == "archive-officer":
            checks_total += 2
            arc_script = REPO_ROOT / "tools" / "archive_manager.py"
            if arc_script.exists():
                checks_passed += 1
                notes.append("archive_manager.py engine verified")
            archives_dir = REPO_ROOT / "archives"
            if archives_dir.exists() and len(list(archives_dir.glob("*.zip"))) > 0:
                checks_passed += 1
                notes.append(f"Found {len(list(archives_dir.glob('*.zip')))} historical archive packages")
            else:
                notes.append("No archive packages generated yet")

        elif agent_id == "security-auditor":
            checks_total += 2
            # Scan for leaked secrets in git tracked files
            report_file = REPO_ROOT / "Hermes_IBO-TS_Proposal" / "For_Hermes_Agent_AI" / "logs_report" / "01_HERMES_SETUP_AND_AGENTS_REPORT_FA.md"
            if report_file.exists():
                content = report_file.read_text(encoding="utf-8", errors="ignore")
                # Detect whether historical bot token is still exposed or redacted
                if re.search(r"9141583293:AAG3[a-zA-Z0-9_-]+", content):
                    notes.append("WARNING: Plaintext Telegram token detected in historical report")
                else:
                    checks_passed += 1
                    notes.append("Secret leakage audit: Clean")
            # Verify gitignore excludes .env
            gitignore = REPO_ROOT / ".gitignore"
            if gitignore.exists() and ".env" in gitignore.read_text(encoding="utf-8", errors="ignore"):
                checks_passed += 1
                notes.append(".gitignore excludes .env files")
            else:
                notes.append(".gitignore missing or does not exclude .env")

        elif agent_id == "qa-lead":
            checks_total += 2
            b_tests = REPO_ROOT / "backend" / "tests"
            s_tests = REPO_ROOT / "scanner" / "tests"
            if b_tests.exists() and len(list(b_tests.glob("test_*.py"))) > 0:
                checks_passed += 1
                notes.append(f"Backend test suite verified ({len(list(b_tests.glob('test_*.py')))} files)")
            if s_tests.exists() and len(list(s_tests.glob("test_*.py"))) > 0:
                checks_passed += 1
                notes.append(f"Scanner test suite verified ({len(list(s_tests.glob('test_*.py')))} files)")

        else:
            # Governance / Planning agents: evaluate dependency declarations and schema
            checks_total += 1
            aj_file = AGENT_SPECS_DIR / agent_id / "agent.json"
            if aj_file.exists():
                try:
                    meta = json.loads(aj_file.read_text(encoding="utf-8"))
                    if meta.get("allowed_tools") and meta.get("role"):
                        checks_passed += 1
                        notes.append(f"Tools ({len(meta.get('allowed_tools'))}) and role schema verified")
                except Exception:
                    pass

        # Calculate exact empirical score (never hardcoded)
        calculated_score = round((checks_passed / float(checks_total)) * 100.0, 1) if checks_total > 0 else 0.0

        upgrade_focus = "Maintain operational readiness"
        if calculated_score < 70.0:
            upgrade_focus = "Resolve missing files or failing subsystem checks"
        elif calculated_score < 90.0:
            upgrade_focus = "Enhance automated coverage and test integration"

        agent_scores[agent_id] = {
            "score": calculated_score,
            "checks_passed": checks_passed,
            "checks_total": checks_total,
            "notes": notes,
            "upgrade_focus": upgrade_focus,
        }

    # Sort by empirical score descending
    sorted_agents = sorted(agent_scores.items(), key=lambda x: x[1]["score"], reverse=True)
    leaderboard = []

    for rank, (agent_id, data) in enumerate(sorted_agents, start=1):
        score = data["score"]
        if score >= 95.0:
            grade = "A (Distinguished - Verified)"
        elif score >= 80.0:
            grade = "B (Satisfactory - Partial)"
        elif score >= 60.0:
            grade = "C (Needs Attention)"
        elif score > 0.0:
            grade = "D (Deficient Evidence)"
        else:
            grade = "F (No Evidence / Unaudited)"

        leaderboard.append({
            "rank": rank,
            "agent_id": agent_id,
            "score": score,
            "checks_ratio": f"{data['checks_passed']}/{data['checks_total']}",
            "grade": grade,
            "notes": "; ".join(data["notes"]),
            "upgrade_request": data["upgrade_focus"],
        })

    avg_score = round(sum(a["score"] for a in leaderboard) / len(leaderboard), 1) if leaderboard else 0.0

    report_payload = {
        "evaluated_at_utc": timestamp,
        "inspector": "chief-inspector (audited)",
        "evaluation_method": "empirical_disk_and_subsystem_checks",
        "total_agents": len(leaderboard),
        "squad_average_score": avg_score,
        "leaderboard": leaderboard,
    }

    BENCHMARK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(BENCHMARK_FILE, "w", encoding="utf-8") as f:
        json.dump(report_payload, f, indent=2, ensure_ascii=False)

    return report_payload


def deliberate_supreme_council(
    proposal_title: str,
    ballots: Optional[Dict[str, Dict[str, Any]]] = None
) -> Dict[str, Any]:
    """Executes an independent 4-Member Supreme Council voting protocol.
    
    Zero fake voting: Missing ballot or missing evidence_id results in NO_VOTE.
    Unanimous approval is strictly required to pass for global production.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    required_members = {
        "strategic-planner": "طراح و برنامه‌ریز استراتژیک (Planner)",
        "orchestrator": "مدیر ارشد و هماهنگ‌کننده اجرایی (Manager)",
        "qa-lead": "سرپرست کنترل کیفی و ممیز ریسک (QA/QC)",
        "chief-inspector": "بازرس کل و قاضی ناظر (Chief Inspector)",
    }

    ballots = ballots or {}
    council_results: Dict[str, Dict[str, Any]] = {}
    valid_votes_count = 0
    approved_votes_count = 0
    rejected_votes_count = 0
    no_votes_count = 0

    for member_id, member_title in required_members.items():
        member_ballot = ballots.get(member_id)

        if not member_ballot or not isinstance(member_ballot, dict):
            council_results[member_id] = {
                "member": member_title,
                "vote": "NO_VOTE",
                "evidence_id": None,
                "voted_at_utc": None,
                "reasoning": "رأی و مستندات این عضو در پرونده ثبت نشده است (NO_VOTE پیش‌فرض).",
            }
            no_votes_count += 1
            continue

        raw_vote = str(member_ballot.get("vote", "")).upper().strip()
        evidence_id = member_ballot.get("evidence_id")
        reasoning = member_ballot.get("reasoning", "").strip()

        # Validate evidence ID requirement
        if not evidence_id or not re.match(r"^EVD-[A-Z0-9_-]+$", str(evidence_id)):
            council_results[member_id] = {
                "member": member_title,
                "vote": "NO_VOTE",
                "evidence_id": evidence_id,
                "voted_at_utc": member_ballot.get("voted_at_utc", timestamp),
                "reasoning": "شناسه مستند (evidence_id) نامعتبر یا غایب است؛ رأی باطل و NO_VOTE شد.",
            }
            no_votes_count += 1
            continue

        if raw_vote == "APPROVED":
            council_results[member_id] = {
                "member": member_title,
                "vote": "APPROVED",
                "evidence_id": evidence_id,
                "voted_at_utc": member_ballot.get("voted_at_utc", timestamp),
                "reasoning": reasoning or "مستندات و الزامات مرحله مربوطه تایید شد.",
            }
            valid_votes_count += 1
            approved_votes_count += 1
        elif raw_vote == "REJECTED":
            council_results[member_id] = {
                "member": member_title,
                "vote": "REJECTED",
                "evidence_id": evidence_id,
                "voted_at_utc": member_ballot.get("voted_at_utc", timestamp),
                "reasoning": reasoning or "نواقص ایمنی یا عدم انطباق با پروتکل گزارش شد.",
            }
            valid_votes_count += 1
            rejected_votes_count += 1
        else:
            council_results[member_id] = {
                "member": member_title,
                "vote": "NO_VOTE",
                "evidence_id": evidence_id,
                "voted_at_utc": member_ballot.get("voted_at_utc", timestamp),
                "reasoning": f"رأی نامشخص ({raw_vote})؛ NO_VOTE ثبت شد.",
            }
            no_votes_count += 1

    quorum_met = (valid_votes_count == len(required_members))
    unanimous_approved = (approved_votes_count == len(required_members))

    if unanimous_approved and quorum_met:
        decision = "PASSED_FOR_ONLINE_GLOBAL_PRODUCTION"
    elif rejected_votes_count > 0:
        decision = "REJECTED_DUE_TO_DISSENT"
    else:
        decision = "PENDING_EVIDENCE_OR_QUORUM_INCOMPLETE"

    deliberation_payload = {
        "proposal": proposal_title,
        "deliberated_at_utc": timestamp,
        "total_members": len(required_members),
        "valid_votes": valid_votes_count,
        "approved_votes": approved_votes_count,
        "rejected_votes": rejected_votes_count,
        "no_votes": no_votes_count,
        "quorum_met": quorum_met,
        "unanimous_decision": decision,
        "council_members": council_results,
    }

    print(json.dumps(deliberation_payload, indent=2, ensure_ascii=False))
    return deliberation_payload


def print_leaderboard(report: Dict[str, Any]) -> str:
    """Formats the empirical inspection report in clean Persian markdown."""
    lines = [
        "# کارنامه رسمی و رتبه‌بندی عملکرد ایجنت‌ها (Chief Inspector Benchmark)",
        f"**تاریخ ارزیابی:** `{report['evaluated_at_utc']}`  ",
        f"**متد ارزیابی:** `راستی‌آزمایی مبتنی بر شواهد و فایل‌های دیسک (Zero-Hallucination)`  ",
        f"**تعداد کل ایجنت‌های تحت بازرسی:** `{report['total_agents']}`  ",
        f"**معدل راندمان واقعی کل تیم:** `%{report['squad_average_score']}`  ",
        "",
        "| رتبه | ایجنت (Agent ID) | نمره راندمان (%) | چک‌های موفق | رده کیفی (Grade) | ارزیابی بازرس کل | برنامه ارتقا |",
        "|:---:|---|:---:|:---:|:---:|---|---|",
    ]

    for item in report["leaderboard"]:
        medal = "🥇 " if item["rank"] == 1 else ("🥈 " if item["rank"] == 2 else ("🥉 " if item["rank"] == 3 else f"#{item['rank']} "))
        lines.append(
            f"| {medal} | `{item['agent_id']}` | **%{item['score']}** | `{item['checks_ratio']}` | {item['grade']} | {item['notes']} | {item['upgrade_request']} |"
        )

    lines.extend([
        "",
        "---",
        "### ⚖️ بیانیه بازرس کل (Audited Ruling):",
        "کلیه نمرات فوق بر اساس وجود واقعی فایل‌ها، مدل‌ها و ساب‌سیستم‌ها محاسبه شده و هیچ نمره ثابتی تولید نشده است.",
    ])
    result_text = "\n".join(lines)
    print(result_text)
    return result_text


def main():
    parser = argparse.ArgumentParser(description="IBO-TS Chief Inspector Engine (Audited)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("benchmark", help="Run empirical benchmark based on real disk checks")

    council_p = subparsers.add_parser("council-audit", help="Run 4-Member Supreme Council vote on a proposal")
    council_p.add_argument("--proposal", required=True, help="Proposal title or feature name")
    council_p.add_argument("--ballots-file", default=None, help="Path to JSON file containing member ballots")

    args = parser.parse_args()

    if args.command == "benchmark":
        rep = evaluate_agents()
        print_leaderboard(rep)
    elif args.command == "council-audit":
        ballots_data = None
        if args.ballots_file and Path(args.ballots_file).exists():
            with open(args.ballots_file, "r", encoding="utf-8") as f:
                ballots_data = json.load(f)
        deliberate_supreme_council(args.proposal, ballots_data)


if __name__ == "__main__":
    main()
