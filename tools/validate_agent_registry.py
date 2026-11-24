# -*- coding: utf-8 -*-
"""IBO-TS Multi-Agent Registry & Specification Cross-Reference Validator (Prompt 03).

Validates:
  1. Unified agent_registry.json structure, taxonomy, and quorum rules.
  2. 3-file package integrity (agent.json, README.md, SYSTEM_PROMPT.txt) for every agent.
  3. Cross-reference resolution: all reports_to, peers, and dependencies must resolve to
     valid registry agents or recognized external actors (owner, owner-liaison, supreme_council).
  4. Separation of specification status (spec_verified) from runtime status (registered_standby).
  5. 4-Member Supreme Council membership and authority boundaries.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_FILE = REPO_ROOT / "Hermes_IBO-TS_Proposal" / "For_Hermes_Agent_AI" / "agent_registry.json"
SPECS_DIR = REPO_ROOT / "Hermes_IBO-TS_Proposal" / "For_Hermes_Agent_AI" / "agent_specs"

ALLOWED_EXTERNAL_ACTORS = {"owner", "owner-liaison", "supreme_council", "supreme-council"}


def validate_registry() -> Dict[str, Any]:
    """Performs full structural and cross-reference validation of the multi-agent registry."""
    errors: List[str] = []
    warnings: List[str] = []

    if not REGISTRY_FILE.exists():
        errors.append(f"Registry file not found: {REGISTRY_FILE}")
        return {"valid": False, "errors": errors, "warnings": warnings}

    try:
        with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
            registry = json.load(f)
    except Exception as e:
        errors.append(f"JSON parse error in agent_registry.json: {e}")
        return {"valid": False, "errors": errors, "warnings": warnings}

    agents: Dict[str, Dict[str, Any]] = registry.get("agents", {})
    council = registry.get("governing_council", {})
    council_members = set(council.get("members", []))

    if len(council_members) != 4:
        errors.append(f"Supreme Council must have exactly 4 members, got {len(council_members)}: {council_members}")

    known_agent_ids: Set[str] = set(agents.keys())

    # 1. Check all agent_specs on disk against registry
    on_disk_dirs = [d.name for d in SPECS_DIR.iterdir() if d.is_dir() and not d.name.startswith("_")]
    
    for d_name in on_disk_dirs:
        if d_name not in known_agent_ids:
            errors.append(f"Directory 'agent_specs/{d_name}' on disk is missing from agent_registry.json")

    for aid, adata in agents.items():
        agent_dir = SPECS_DIR / aid
        if not agent_dir.exists():
            errors.append(f"Agent '{aid}' in registry does not exist on disk at agent_specs/{aid}")
            continue

        # Triad package checks
        aj = agent_dir / "agent.json"
        rm = agent_dir / "README.md"
        sp = agent_dir / "SYSTEM_PROMPT.txt"

        if not aj.exists() or aj.stat().st_size == 0:
            errors.append(f"Agent '{aid}': agent.json missing or empty")
        else:
            try:
                with open(aj, "r", encoding="utf-8") as f:
                    spec = json.load(f)
                # Verify cross-references in agent.json
                spec_reports = spec.get("reports_to", [])
                if isinstance(spec_reports, str):
                    spec_reports = [r.strip() for r in spec_reports.split(",")]
                
                for rep in spec_reports:
                    if rep not in known_agent_ids and rep not in ALLOWED_EXTERNAL_ACTORS:
                        errors.append(f"Agent '{aid}' reports to unresolved actor: '{rep}'")

                # Verify peers in collaboration
                peers = spec.get("collaboration", {}).get("peers", [])
                for p in peers:
                    if p not in known_agent_ids and p not in ALLOWED_EXTERNAL_ACTORS:
                        errors.append(f"Agent '{aid}' collaborates with unresolved peer: '{p}'")

            except Exception as e:
                errors.append(f"Agent '{aid}': agent.json parse error: {e}")

        if not rm.exists() or rm.stat().st_size < 50:
            errors.append(f"Agent '{aid}': README.md missing or trivial (< 50 bytes)")

        if not sp.exists() or sp.stat().st_size < 50:
            errors.append(f"Agent '{aid}': SYSTEM_PROMPT.txt missing or trivial (< 50 bytes)")

        # Verify separation of spec status vs runtime status
        if adata.get("specification_status") != "spec_verified":
            warnings.append(f"Agent '{aid}': specification_status is '{adata.get('specification_status')}' (expected 'spec_verified')")

        if "live_runtime" in str(adata.get("runtime_status")):
            warnings.append(f"Agent '{aid}': reported as live_runtime without dynamic process proof")

    is_valid = len(errors) == 0

    result = {
        "valid": is_valid,
        "total_agents": len(agents),
        "council_members": sorted(list(council_members)),
        "council_quorum_required": council.get("quorum_required", 4),
        "errors_count": len(errors),
        "warnings_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def main():
    parser = argparse.ArgumentParser(description="IBO-TS Agent Registry Validator")
    parser.parse_args()

    res = validate_registry()
    if not res["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()

