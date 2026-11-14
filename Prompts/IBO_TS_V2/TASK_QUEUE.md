# IBO-TS V2 — ORDERED PHASE QUEUE

Follow `00_MASTER_EXECUTION_PROMPT.md`, `01_GLOBAL_PROTECTION_RULES.md`, and the applicable phase prompt.

| Order | Phase | Scope | Status |
|---|---|---|---|
| 0 | Read-only baseline and impact audit | Repository instructions, complete file inventory, feature/runtime/dependency audit, bug inventory, UI/language/auth/data/email architecture, protected-domain boundary | DONE — 100% — OK |
| 1 | Safe bug fixes and stability | Reproducible bugs outside the frozen trading-analysis domain; focused fixes and regression coverage | NOT_STARTED |
| 2 | UI/UX and responsive design | Design consistency, components, accessibility, responsive layouts, visual polish | NOT_STARTED |
| 3 | Multilingual UI | Language architecture, Persian/English resources, language switch, RTL/LTR, persistence and translation coverage | NOT_STARTED |
| 4 | Outbound transactional email | Automated outgoing account/system emails from approved IBO-TS domain identities; no inbox/mailbox requirement | NOT_STARTED |
| 5 | Supabase Auth and dual storage | Existing-provider-only social login, preserve local DB, Supabase replication, CSV archival, Google Drive backup feasibility | NOT_STARTED |
| 6 | V2 closure and acceptance | Read every V2 prompt, derive complete TODO, checkbox/evidence tracking, STANDARD / HARD 2X / EXTRA HARD tests, final audit | NOT_STARTED |

## Queue rules

- Execute phases serially. Do not skip a failed acceptance gate.
- Phase 0 is read-only and must establish the actual code/runtime baseline before implementation.
- The owner has prohibited all changes to the analyzer, strategy, analytical engine, scanner decisions, and signal outputs. This applies to every phase and every test tier.
- UI, language, authentication, data and email work must preserve existing payment, subscription, account, and authorization semantics.
- Do not start production deployment, DNS changes, provider changes, paid services, real purchases, live trades, or service restarts without separate explicit approval.
- Update a phase status only after evidence and acceptance tests exist.
- Add future owner requests as separately identified amendments; do not silently expand this closed V2 scope.
- When the owner declares V2 closed, execute Phase 6 against every file in this directory, including this file and the closure prompt.
- Every applicable requirement must be checked individually. A phase cannot be marked DONE merely because its parent feature appears to work.
- Test account/subscription/robot-entitlement verification must use synthetic fixtures, mocks, or sandbox mode; never start a live robot or make a real purchase under this prompt.
