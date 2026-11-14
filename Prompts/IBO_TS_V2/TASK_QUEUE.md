# IBO-TS V2 — ORDERED PHASE QUEUE

Follow `00_MASTER_EXECUTION_PROMPT.md` and `01_GLOBAL_PROTECTION_RULES.md`.

| Order | Phase | Scope | Status |
|---|---|---|---|
| 0 | Read-only baseline and impact audit | Repository instructions, feature inventory, bug inventory, UI/language/email architecture, protected-domain boundary | NOT_STARTED |
| 1 | Safe bug fixes and stability | Reproducible bugs outside the frozen trading-analysis domain; focused fixes and regression coverage | NOT_STARTED |
| 2 | UI/UX and responsive design | Design consistency, components, accessibility, responsive layouts, visual polish | NOT_STARTED |
| 3 | Multilingual UI | Language architecture, Persian/English resources, language switch, RTL/LTR, persistence and translation coverage | NOT_STARTED |
| 4 | Outbound transactional email | Automated outgoing account/system emails from approved IBO-TS domain identities; no inbox/mailbox requirement | NOT_STARTED |

## Queue rules

- Execute phases serially. Do not skip a failed acceptance gate.
- Phase 0 is read-only and must establish the actual code baseline before implementation.
- The owner has prohibited all changes to the analyzer, strategy, analytical engine, and signal outputs. This applies to every phase.
- UI, language, and email work must use existing APIs and business rules; do not change account, payment, subscription, or authorization semantics.
- Do not start production deployment, DNS changes, provider changes, or service restarts without separate explicit approval.
- Update a phase status only after evidence and acceptance tests exist.
- Add future owner requests as new queue items only after documenting dependencies and scope. Never invent or silently expand tasks.
