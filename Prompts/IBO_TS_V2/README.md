# IBO-TS V2 — Product Quality, UI, Multilingual, and Outbound Email

This directory contains the V2 work plan for improvements that do **not** alter the trading-analysis engine.

## Start here

1. Read `00_MASTER_EXECUTION_PROMPT.md`.
2. Read `01_GLOBAL_PROTECTION_RULES.md`.
3. Follow `TASK_QUEUE.md` in order.
4. Read the active phase prompt completely before any work.
5. Inspect repository instructions and the actual implementation before proposing edits.

## V2 scope

- Bug investigation and safe fixes outside the protected trading-analysis domain.
- UI/UX improvements and consistent responsive design.
- Multi-language user interface, initially Persian and English.
- Automated outbound transactional email using IBO-TS domain sender identities, without requiring an inbound mailbox.

## Explicitly out of scope

The analyzer, analytical engine, strategies, indicators, signal generation/output, signal ranking/scoring, market filters, trade decisions, order execution, TP/SL, leverage, margin, portfolio risk, and emergency-stop behavior are frozen. See the global protection rules.

## Execution rule

This directory is a prompt/specification pack. Creating these documents does not authorize application-code changes, DNS changes, provider account actions, deployment, or production restarts. Each phase has its own scope and acceptance gate.
