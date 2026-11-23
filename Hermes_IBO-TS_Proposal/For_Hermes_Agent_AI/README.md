# Hermes Agent AI — IBO-TS

**Status:** Phase 0 — Preparation and discovery  
**Repository:** irancoincfb-star/IBO-TS  
**Branch targeted:** main

This directory contains the versioned, model-independent governance and prompt specifications for a future Hermes-based multi-agent organization supporting IBO-TS.

It is documentation and planning only. Creating these files does not install, activate, connect, or authorize any agent.

## Phase roadmap

- Phase 0: project discovery, baseline, constraints, risks, and prompt-package conventions.
- Phase 1: organization chart, governance, authority, communication, and escalation.
- Phase 2: individual agent charters and prompt packages.
- Phase 3: mapping specifications to the installed Hermes version, profiles, subagents, tools, MCP, scheduling, and isolation.
- Phase 4: controlled implementation in a separate branch and non-production environment.
- Phase 5: validation, security tests, owner approval, staged rollout, and rollback.
- Phase 6: monitoring, maintenance, upgrades, and retirement.

## Phase 0 documents

- `00_PHASE_0_CHARTER_FA.md`: mission, scope, deliverables, and stop conditions.
- `01_PROJECT_DISCOVERY_FA.md`: evidence-based repository and infrastructure discovery.
- `02_GUARDRAILS_FA.md`: non-negotiable safety and change rules.
- `03_AGENT_PACKAGE_STANDARD_FA.md`: required file bundle for every future agent.
- `04_DISCOVERY_CHECKLIST_FA.md`: discovery checklist and reporting requirements.
- `05_DECISIONS_CHANGELOG_FA.md`: decision log and version history.
- `agent_specs/README.md`: future agent package index.
- `agent_specs/_templates/`: reusable TXT, JSON, and Markdown templates.

## Rules for future updates

1. Do not silently overwrite decisions or agent permissions.
2. Record changes in the changelog and preserve version history.
3. Keep agent identity, role, and permissions independent of the underlying model vendor.
4. Record evidence, date, reviewer, and confidence for material claims.
5. Never commit credentials, tokens, private keys, customer data, or production secrets.
6. Read the repository's root-level agent instructions before making any repository change.
