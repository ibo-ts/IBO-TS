# Performance Center Redesign — Living TODO

**Governing prompt:** `06_PERFORMANCE_CENTER_REDESIGN_PROMPT.md`  
**Workstream status:** NOT STARTED — registered only; execution has not begun.  
**Rule:** An item becomes `VERIFIED 100%` only after all acceptance criteria pass and evidence is independently reviewed.

## Status definitions

- `NOT STARTED` — not attempted.
- `IN PROGRESS` — work has begun; acceptance is not yet met.
- `BLOCKED` — cannot proceed; blocker and owner action must be recorded.
- `READY FOR REVIEW` — implementation/test evidence is available; independent review is pending.
- `VERIFIED 100%` — all acceptance criteria passed, evidence is logged, and independent review confirmed it.

## Task checklist

| ID | Task | Dependency | Status | Acceptance criteria | Evidence / Reference | Verified by | Last updated |
|---|---|---|---|---|---|---|---|
| PC-001 | Read repository root and local agent instructions; inspect branch and working tree | None | NOT STARTED | Instructions reviewed; branch and working tree recorded; no unrelated changes overwritten | Pending | Pending | Not started |
| PC-002 | Confirm visible headed Playwright + installed Chrome can launch on the Windows desktop | PC-001 | NOT STARTED | Real Chrome window opens visibly and remains observable; no headless fallback | Pending | Pending | Not started |
| PC-003 | Locate and verify UI/UX Pro Max skill and read its actual documentation/resources | PC-001 | NOT STARTED | Actual skill source/version/files recorded; missing resources disclosed | Pending | Pending | Not started |
| PC-004 | Inspect the actual chart library/version and review all 25 chart catalog entries | PC-003 | NOT STARTED | Evidence-backed selection/rejection matrix completed; chart provenance restrictions respected | Pending | Pending | Not started |
| PC-005 | Research authoritative UX, accessibility, responsive and visualization guidance | PC-003 | NOT STARTED | Sources, dates, URLs, applicable principles and decisions documented | Pending | Pending | Not started |
| PC-006 | Audit current Performance page on ibo-ts.ir using visible Chrome | PC-002 | NOT STARTED | Components, layout, interactions, states and issues documented | Pending | Pending | Not started |
| PC-007 | Audit current Performance page on ibo-ts.com using visible Chrome | PC-002 | NOT STARTED | Domain-specific differences, components, layout, interactions and issues documented | Pending | Pending | Not started |
| PC-008 | Audit desktop, tablet and mobile layouts on both domains | PC-006, PC-007 | NOT STARTED | Actual rendered sizes, text wrapping, overflow, chart and touch behavior checked | Pending | Pending | Not started |
| PC-009 | Investigate profile/avatar unauthenticated-access regression | PC-002 | NOT STARTED | Intended access policy established; authorized unauthenticated and authenticated scenarios tested; backend/API boundary checked | Pending | Pending | Not started |
| PC-010 | Produce information architecture and evidence-backed design decisions | PC-004, PC-005, PC-006, PC-007, PC-008 | NOT STARTED | Layout hierarchy, component placements and rationale documented; owner approval obtained if required | Pending | Pending | Not started |
| PC-011 | Implement approved in-scope UI/UX and functional corrections on a feature branch | PC-010 | NOT STARTED | Existing features preserved; protected business/trading logic untouched; rollback plan available | Pending | Pending | Not started |
| PC-012 | Run visible headed Playwright before/after tests on both domains and responsive viewports | PC-011 | NOT STARTED | Required scenarios pass; screenshots and test outputs recorded | Pending | Pending | Not started |
| PC-013 | Independent code, security, accessibility and evidence review | PC-012 | NOT STARTED | Reviewer checks diffs, tests, evidence and protected-scope boundaries; findings resolved | Pending | Pending | Not started |
| PC-014 | Reconcile TODO, execution log, evidence and final delivery report | PC-013 | NOT STARTED | Every completion claim has traceable evidence and independent verification; blockers disclosed | Pending | Pending | Not started |

## Blockers and owner decisions

| Date/time | Related task | Blocker / decision required | Owner action | Resolution |
|---|---|---|---|---|
| Pending | — | No execution blocker assessed yet; preflight has not started | — | — |

## Change history

- Initial checklist created when the workstream prompt was registered. All tasks remain NOT STARTED; no implementation or tests are claimed.
