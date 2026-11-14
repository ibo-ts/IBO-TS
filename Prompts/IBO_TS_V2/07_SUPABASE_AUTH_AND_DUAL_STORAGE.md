# PHASE 5 — SUPABASE AUTH, DUAL DATABASE, DATA ARCHIVING & GOOGLE DRIVE EVALUATION

This phase adds Supabase authentication and a carefully controlled data-storage/archiving architecture. It does not authorize changes to trading logic, live payment behavior, production secrets, or destructive data migrations.

## 0. Mandatory preflight

Before implementation, inspect the current repository, deployment configuration, local database, Supabase project configuration, authentication flows, CSV formats, payment/subscription models, and all existing integrations.

The owner reports that a backend environment file (possibly `backend/.env`, `.env.supabase`, `.env.secrets`, or another name) contains Supabase-related URLs, tokens, API settings, and a legacy token. Locate the actual file by inspecting the repository; do not assume its name or print any secret value.

Determine the actual deployed application version and database state. Distinguish verified implementation from configuration that merely appears in a prompt or dashboard.

Never commit, display, log, or copy real API keys, access tokens, refresh tokens, service-role keys, passwords, or private credentials. Do not overwrite or rotate existing credentials without a separate approved plan. Confirm that secret-bearing files are excluded from Git and that no secret has already been exposed in tracked history; report suspected exposure without reproducing the value.

## 1. Supabase Auth as the central identity service

The owner wants Supabase Auth to manage the IBO-TS sign-up/sign-in identity and sessions, while preserving the current login popup and existing Google and Telegram options.

First inspect the existing authentication implementation, Supabase project settings, configured providers, callback URLs, redirect allow-list, current user records, and account-linking behavior.

Use only social providers that are actually available as ready-to-configure providers in the owner's Supabase project/dashboard and supported by the active Supabase plan. The owner explicitly does not want invented providers, arbitrary provider buttons, or a fabricated list.

- Read the actual available/configured provider list from the project settings and verify each provider's current support against official Supabase documentation.
- Preserve Google.
- Preserve Telegram's existing integration. Do not falsely label Telegram as a built-in Supabase provider if the actual project uses a separate Telegram integration. Integrate it safely with the central identity model only if the existing implementation and supported flow allow it.
- Do not add custom OAuth/OIDC providers, create new external provider applications, or request additional credentials as part of this phase unless the owner separately approves.
- Render a provider button only when the provider is genuinely configured and usable. Mark incomplete provider configurations as pending in the report, not as working login methods.
- The number of buttons must reflect the real available providers; do not create thousands of placeholder buttons. If the list becomes long, use a searchable/expandable provider picker.

Make Supabase Auth the central identity/session authority without creating competing parallel authentication systems. Preserve current user IDs and map existing accounts carefully. Prevent duplicate accounts and account takeover. Link identities only after verified ownership; matching display names or unverified email addresses are not sufficient.

Preserve sign-up, sign-in, sign-out, session refresh, password recovery, email verification, and current Google/Telegram behavior. Use secure OAuth state/PKCE where supported, validate callbacks, restrict redirect destinations, and test both `ibo-ts.ir` and `ibo-ts.com` plus the actual Android/PWA return paths.

Do not change payment, subscription entitlement, admin-role, or trading permissions as a side effect of authentication migration.

## 2. Preserve the local IBO-TS database

The existing dedicated local database remains part of IBO-TS and must not be removed, replaced, or silently demoted.

Inspect its engine, schema, data ownership, backup process, and production use. Retain local operation during Supabase outages. Do not assume the local database is disposable cache.

Design a dual-storage architecture:
- Local database: continues to support the application's existing operational needs and availability.
- Supabase database: stores the approved central cloud copy and queryable records described below.
- A durable synchronization/outbox mechanism: records pending changes locally and transfers them asynchronously and safely.

Do not introduce synchronous network dependency into latency-sensitive or protected trading paths. This phase is for persistence/replication only and must not change when or how signals or trades are generated.

## 3. Supabase data model and records

Inspect the actual data first. Reuse existing tables and schemas where appropriate; do not create duplicate or speculative tables.

Design normalized, indexed tables and relationships for the applicable data domains, including:
- user identity mapping and profile metadata;
- immutable username after account creation/confirmation;
- subscriptions, plan, start/end timestamps, expiration and renewal state;
- payment and transaction records, provider references, status, amounts and currency;
- signal records and history, including existing signal identifier/name, timestamps and user association where applicable;
- signal counts and performance summaries;
- PNL and other existing CSV/project metrics;
- CSV import/batch manifests and synchronization checkpoints;
- audit and synchronization logs.

These are data domains, not a mandate to create a table for every bullet. Derive the final schema from the actual application and data contracts.

Preserve complete historical records and relationships. Use exact decimal/numeric types appropriate for money and financial metrics; do not introduce floating-point rounding errors. Store timestamps consistently with timezone information. Add unique constraints and foreign keys only after validating existing data.

Username immutability must be enforced server-side and, where appropriate, with database constraints/triggers—not merely by disabling a frontend input. Any exceptional administrative correction must be permission-controlled and audited.

Payment records must be append-safe and auditable. Do not infer a successful payment from a client redirect or UI state; use the existing trusted backend/provider confirmation flow. Do not alter payment gateway credentials, callbacks, webhooks, or purchase logic in this phase.

## 4. CSV ingestion and batch synchronization

Inventory every relevant CSV format and its source, writer, schema, size, and consumers. Do not assume all CSV files contain the same fields.

Implement configurable batch transfer, with 500 or 1,000 records as initial example thresholds—not hard-coded universal limits. Transfer only records not previously confirmed as synchronized.

Each batch must:
1. have a stable batch ID and deterministic record identifiers;
2. validate schema, required fields, types, timestamps and ownership;
3. use idempotent upserts or an equivalent deduplication strategy;
4. transfer in bounded batches with retry/backoff;
5. record counts and a checksum or equivalent integrity evidence;
6. verify destination counts and sampled/full integrity as appropriate;
7. mark records synchronized only after verification;
8. preserve failed or uncertain records in a durable retry queue.

If Supabase is unavailable, local writes continue and the outbox retains pending records. Never lose a record because a network call failed or a process restarted.

## 5. Local CSV compaction and performance summaries

The owner wants local CSV processing and disk usage to remain lightweight. After full records have been transferred and verified, the application may rotate/archive the local CSV and maintain compact per-user/per-period summaries, such as PNL totals, signal counts, and a small set of existing performance metrics.

Rules:
- The full raw/history dataset must remain recoverable from the verified cloud archive/database or another verified backup.
- A compact summary is not a replacement for the original records.
- Never delete or truncate source CSV data before successful transfer, integrity verification, and a tested recovery path.
- Never reduce signal history to summaries if that would destroy required auditability or the ability to reconstruct existing reports.
- Do not invent, recompute, reinterpret, rank, score, filter, or alter signals or trading metrics. Read and persist only values already produced by existing authorized components.
- Choose rotation thresholds based on measured disk/processing behavior; 500/1,000 are configurable examples only.

## 6. Google Drive — evaluate as an additional backup/archive destination

The owner asks whether Google Drive can help preserve database and CSV data automatically using Google APIs.

Evaluate this as an additional backup/archive layer, not as a replacement for either the local database or Supabase.

Inspect official Google Drive API documentation and the project's actual Google Cloud configuration. Determine the safest supported authentication method for server-to-server access to the owner's intended Drive location. Do not assume that a simple API key grants private Drive access; verify whether OAuth consent/refresh credentials or a service account and explicit folder sharing/ownership arrangement are required for the chosen setup.

Assess:
- whether the intended Drive account/folder can be accessed by the backend;
- authentication and least-privilege scopes;
- upload/update/list/download permissions;
- file size and resumable upload support;
- API quotas and rate limits;
- encryption in transit and at rest, plus client-side encryption where appropriate;
- retention, versioning, restore and integrity verification;
- backup scheduling and resource consumption;
- credential storage and revocation procedure.

If supported and approved, use Drive for scheduled encrypted backup bundles, database exports, and verified CSV archives—not as a live relational database or a substitute for Supabase queries.

Do not create Google Cloud projects, OAuth clients, service accounts, share folders, enable paid services, or modify Google account permissions without the owner's separate approval. If configuration is missing, produce the exact required setup steps and stop only that integration; continue independent work.

## 7. Security and access controls

- Enable and test Supabase Row Level Security for user-scoped records.
- Define explicit least-privilege policies for end users, backend service roles, and administrators.
- Keep service-role credentials exclusively server-side.
- Do not expose private payment, identity, or other users' records through client queries.
- Encrypt backup archives and protect encryption keys separately from the archive.
- Do not place secrets in GitHub, CSV exports, client bundles, logs, or reports.
- Minimize personal data and retain only fields required by the actual product and approved business purposes.

## 8. Backup, migration, recovery and rollback

Before schema or data changes:
- create and verify a recoverable backup;
- record table and row counts, schema versions, and relevant CSV manifests;
- test restoration in a safe non-production environment where available;
- document forward and rollback migrations;
- use additive, backward-compatible schema changes first;
- never overwrite or delete production records during an unverified migration.

Do not perform a production migration, production restore, destructive CSV rotation, or live credential change without separate explicit approval.

## 9. Tests and acceptance criteria

Run relevant unit, integration, API, backend, frontend, and end-to-end tests for:
- existing login popup and Google login;
- existing Telegram login;
- each genuinely configured Supabase social provider;
- callback and redirect validation;
- duplicate-account prevention and verified account linking;
- username immutability;
- local database writes while Supabase is offline;
- outbox persistence and restart recovery;
- batch transfer at configured thresholds;
- duplicate/retry behavior and integrity checks;
- CSV archive/rotation only after verified transfer;
- summary accuracy against source records;
- RLS isolation between users;
- payment/subscription data preservation and regression tests;
- Google Drive backup/restore only if separately configured and approved.

Do not claim a provider or backup integration works unless an end-to-end test proves it. Clearly distinguish implemented, configured, awaiting owner credentials/approval, and verified.

## 10. Reporting

Report:
- actual Supabase providers available in the owner's project and their verified status;
- Google and Telegram preservation results;
- local and Supabase schema/data inventory;
- tables reused or added and migration plan;
- record counts before/after synchronization;
- batches succeeded, failed, pending and retried;
- CSV rotation/compaction behavior and recoverability;
- Google Drive feasibility, required permissions, quotas and missing setup;
- backup and restore test results;
- security/RLS checks;
- files changed, exact tests run, unresolved risks and rollback steps.

## 11. Absolute protected-domain boundary

This phase is limited to authentication, persistence, replication, archiving and backup.

Do not modify or indirectly affect the analyzer, analytical engine, scanner decision logic, strategies, indicators, filters, scoring/ranking, signal generation/output, trade decisions, TP/SL, leverage, margin, risk controls, order execution, bot behavior or emergency stop.

If persistence appears to require changes inside any frozen trading component, stop that specific integration and report the boundary. Do not patch the protected component.

## 12. Execution ownership

Antigravity is responsible for inspecting, implementing, testing and reporting all authorized work itself. Do not merely hand the owner manual terminal commands for work the agent can perform.

However, stop before any action requiring unavailable credentials, external account-owner setup, production approval, paid service activation, destructive migration, or live deployment. Continue independent authorized tasks and report the exact blocker without fabricating success.
