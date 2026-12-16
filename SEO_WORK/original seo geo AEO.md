# ORIGINAL SEO / GEO / AEO — MASTER IMPLEMENTATION DIRECTIVE FOR IBO-TS

Document type: authoritative, merged implementation brief  
Target repository: ibo-ts/IBO-TS  
Target branch: main  
Target directory: SEO_WORK  
Target file: original seo geo AEO.md  
Execution owner: OpenCode, operating against the checked-out IBO-TS repository  
Production runtime owner: an independently deployed IBO-TS SEO Supervisor service

---

## 0. MANDATE, OUTCOME, AND NON-NEGOTIABLE DEFINITION OF DONE

Implement a complete, production-grade, autonomous SEO + GEO + AEO monitoring and optimization system for the IBO-TS ecosystem. The system must continuously discover, crawl, analyze, compare, report on, and help improve both official IBO-TS websites:

- English / international: https://ibo-ts.com
- Persian / Iran: https://ibo-ts.ir

The result is not a one-time audit, a local script, a notebook, a developer-only command, a desktop-only workflow, a manually started OpenCode task, or a crawler that stops when an IDE session closes. The required result is a persistent production service that remains operational when OpenCode is closed, uninstalled, disconnected, or unavailable; when a developer workstation is offline; and after ordinary application or worker restarts. It must start automatically under its production process supervisor, resume unfinished work from durable state, continue its configured schedule, preserve crawl and analytics history, and report its own health.

OpenCode is the development, repository inspection, installation, and maintenance interface only. OpenCode must not be a runtime dependency, scheduler, heartbeat, hosting process, credential store, or single point of failure.

The implementation is complete only after the actual source code, deployment configuration, persistent storage, live scheduled execution, both domain profiles, analytics synchronization, Telegram delivery, recovery behavior, and acceptance tests have been verified with observable evidence. A plan, mockup, local-only demonstration, passing unit tests alone, or a successful deployment message is not proof of completion.

Do not stop after writing documentation or proposing architecture. Inspect the repository, implement the working system, deploy it through the real connected infrastructure, execute validation, and report exact evidence. If a necessary account integration or credential is genuinely unavailable, implement the complete adapter/configuration path, identify the precise missing external authorization, and continue all independently possible work without fabricating a successful connection.

## 1. REPOSITORY DISCOVERY AND SOURCE PROJECT VALIDATION

1. Inspect the complete IBO-TS repository and current Git state before changing implementation files. Identify the default branch, recent commits, existing deployment topology, backend entry points, existing workers, background jobs, database configuration, health endpoints, logging conventions, Telegram integration, and any existing SEO/GEO/AEO code or documentation.
2. Locate and inspect the Scrawly SEO crawler project previously identified for this task. Candidate references previously surfaced were:
   - Persian-interface candidate: https://github.com/abalfazljam/scrawly-seo-crawler
   - Possible upstream: https://github.com/IliasSami/scrawly-seo-crawler
   These are discovery leads, not permission to assume repository identity, ownership, current availability, code quality, license, or compatibility. Verify canonical repository URLs, default branches, latest commits, license, dependencies, execution model, supported platforms, crawl engine, persistence model, command-line interfaces, API interfaces, and actual capabilities from repository files and official project documentation.
3. Fork the correct source project into the authorized IBO-TS GitHub ownership where appropriate. Preserve upstream attribution and license obligations. Keep a documented upstream remote/reference and a traceable record of the imported commit. Do not copy code with incompatible licensing.
4. Distinguish the crawler application, crawl engine, desktop UI, MCP server, scheduler, and persistent worker. Do not treat them as interchangeable. In particular, do not assume an MCP interface starts crawls, schedules jobs, runs continuously, stores history, or performs write operations unless the code proves that capability. A read-only MCP connection is an optional inspection interface, not the production scheduler.
5. Determine whether the selected Scrawly code can genuinely run unattended as a headless, server-side, long-lived service. If it is primarily a desktop application, do not merely wrap its GUI in a server and claim production readiness. Reuse its compatible crawl engine or adapt its code into a service-safe worker where licensing permits. If required capabilities are absent, implement the missing scheduler, durable job orchestration, storage, and adapters in IBO-TS or choose a compatible open-source component after documenting the reason. Preserve the requested Scrawly lineage where technically and legally appropriate.
6. Compare the chosen implementation against the real production environment and existing IBO-TS patterns. Reuse working components when safe; avoid duplicate services, unnecessary dependencies, and parallel implementations of features already present.
7. Record a factual baseline before changes: current live state, existing SEO utilities, existing monitoring, domain routes, sitemap/robots locations, available analytics integrations, current Railway services, database options, and any known gaps. Do not invent baseline measurements.

## 2. PRODUCTION ARCHITECTURE — INDEPENDENT, ALWAYS-ON SERVICE

Create a dedicated, independently managed production service with a clear name such as:

- Railway service: ibo-ts-seo-supervisor
- Logical system: IBO-TS SEO / GEO / AEO Supervisor
- Internal components: crawler engine, scheduler, durable job queue, analytics collectors, analysis agents, report generator, Telegram notifier, health monitor, and operator interface/API as appropriate.

The service must run independently of the primary IBO-TS application process. It may live in the same Railway project if that is the safest and most economical compatible arrangement, but it must be a separate deployable service/process with its own start command, health status, restart behavior, resource profile, and logs. Do not make a crawler import or heavy crawl job block ordinary API or trading-platform request handling.

### 2.1 Runtime independence

- Production startup must be automatic through Railway service configuration and the service's real process entry point.
- Use an appropriate long-running worker/service process, not a short-lived request handler, local terminal session, GitHub Actions schedule as the sole runtime, Colab session, desktop app, or OpenCode process.
- Closing OpenCode, shutting down the developer device, disconnecting a browser, or ending a coding session must not stop scheduled production work.
- Configure automatic restart/recovery for process exits and deploy/restart events using the actual capabilities of the selected hosting environment.
- Add a startup preflight that validates required configuration and storage connectivity, initializes the scheduler and workers, registers domain profiles, and emits a truthful ready/healthy state.
- Startup failure must be visible and diagnosable. Do not report healthy while the scheduler, queue, storage, or required worker is unavailable.
- The supervisor must distinguish process liveness from functional readiness. Provide liveness and readiness health checks.
- Use graceful shutdown: stop accepting new work, finish or safely checkpoint active tasks, release leases/locks, persist progress, close connections, and allow the process supervisor to restart safely.
- Recover queued, leased, interrupted, and retryable jobs after restart. Never silently lose a scheduled crawl because the worker restarted.
- Apply idempotency keys and distributed/job locks so duplicate scheduler ticks, overlapping deploys, or multiple worker replicas do not run the same logical job concurrently unless explicitly allowed.
- Use bounded concurrency, request timeouts, rate limits, retries with exponential backoff and jitter, and a dead-letter/error state for exhausted jobs.
- Keep the system observable through structured logs, metrics, traces where available, job identifiers, crawl identifiers, domain identifiers, and clear failure reasons.

### 2.2 Durable state and storage

Persist all state needed to resume and compare operations. This includes domain profiles, schedules, crawl runs, discovered URLs, page results, issue records, issue status/history, crawl diffs, analytics snapshots, synchronization watermarks, report history, job states, retry counts, health events, and configuration revisions.

Use an already available durable production database when it is suitable. Inspect the real Railway-linked database resources first. Prefer a properly managed persistent relational database such as PostgreSQL for shared state, concurrent workers, history, and transactional job coordination. Do not assume a local SQLite file or container filesystem is durable across deploys. SQLite may be used for local development or a deliberately persistent single-process design only when its operational constraints are proven acceptable.

Provide versioned schema migrations, indexes for domain/time/status lookups, retention and archival policies, backup/restore procedures, and transaction-safe writes. Never overwrite historical analytics or crawl records merely to store the latest state. Preserve enough history to support trend comparisons and issue recurrence analysis.

### 2.3 Separation of concerns

Keep crawler execution, scheduling, analytics ingestion, issue analysis, report rendering, Telegram delivery, and health supervision modular. A failure in Telegram delivery must not erase a crawl result. A failed analytics sync must not prevent a technical crawl. A crawl timeout must not crash the API. Use independent job types and retries.

## 3. TWO SEPARATE DOMAIN PROFILES — FULL LANGUAGE AND URL COVERAGE

Create two first-class, independently configurable domain profiles:

### Profile A — International / English
- Primary domain: ibo-ts.com
- Expected primary language: English
- Purpose: international discovery, global SEO, GEO, AEO, content quality, and conversion readiness.

### Profile B — Persian / Iran
- Primary domain: ibo-ts.ir
- Expected primary language: Persian (fa)
- Purpose: Persian-language discovery, local search relevance, Persian technical SEO, GEO, AEO, and conversion readiness.

The domains must be analyzed independently and also compared at ecosystem level. Never combine their URL inventories, canonical decisions, indexation states, keyword reports, content language, or analytics properties as if they were one website.

For each domain:

1. Discover the canonical host, HTTPS behavior, preferred hostname, redirect chain, robots.txt, sitemap index, all child sitemaps, and relevant language/translation routes.
2. Crawl every eligible first-party URL discoverable through valid sitemaps and internal links, including all public pages, feature/function pages, documentation, specialties, AI pages, affiliate pages, pricing/subscription pages, FAQ/help/support/legal pages, downloads, blog/news if present, and relevant app or landing pages.
3. Discover both linked and unlinked-but-sitemap-listed pages. Detect orphan pages, broken internal links, duplicate URLs, pagination, query parameters, trailing slash variants, case variants, and redirect destinations.
4. Follow internal links within the configured first-party scope and respect explicit allow/deny rules. Do not crawl arbitrary external websites as if they were IBO-TS pages. Record external references and link targets separately.
5. Render JavaScript-dependent pages when a non-rendered request cannot observe the real user-visible content. Use a resource-bounded rendering strategy, cache where safe, and identify pages whose rendered state differs materially from their raw HTML.
6. Maintain an explicit URL normalization policy. Avoid infinite URL spaces caused by tracking parameters, filters, calendars, search routes, sessions, or duplicate query combinations. Preserve meaningful indexable parameterized routes when evidence shows that they are canonical pages.
7. Identify language variants and translation pairs. Validate hreflang reciprocity, valid language/region codes, canonical consistency, translated content equivalence, and correct language switch behavior.
8. Check canonical URLs, redirect chains, HTTP response status, indexability directives, robots rules, sitemap inclusion, internal link targets, and cross-domain references.
9. Do not assume every URL should be indexed. Report the reason for indexability or exclusion and recommend canonical/noindex/redirect changes only after validating product intent and current site behavior.
10. Keep each domain's profile, settings, crawl history, sitemap inventory, analytics property identifiers, and Telegram report section distinct.

### 3.1 Domain isolation and data correctness

Use explicit domain IDs and enforce them in the database, queue, analytics adapters, reports, and dashboards. A URL discovered on ibo-ts.com must not accidentally be stored under ibo-ts.ir, or vice versa. Normalize hostnames safely and reject out-of-scope hosts. Cross-domain alternate links and hreflang references must be represented explicitly rather than merged.

## 4. CRAWL SCHEDULE, JOB POLICIES, AND COVERAGE

Implement a durable scheduler with a configurable crawl interval. The supported interval choices must include 1 hour, 4 hours, and 6 hours. Make the active setting configurable without a code change; use 4 hours as the initial production default unless current measured load and owner configuration justify another option. Do not run three duplicate schedules merely because three options are supported.

Required execution policy:

- Incremental crawl: at the configured 1/4/6-hour interval. Recheck changed, recently failing, newly discovered, important, and previously problematic URLs first. Use last-modified/ETag hints only as optimization hints, never as the only correctness check.
- Daily full crawl: independently schedule a complete eligible URL inventory crawl for both domains at a configurable low-load time. Do not let an incremental crawl silently replace the daily full crawl.
- Weekly deep audit: run expanded technical SEO, internal linking, duplicate/thin-content, structured-data, render differences, indexability, performance sampling, GEO/AEO readiness, and analytics trend diagnostics.
- Manual on-demand crawl: provide a controlled way for an operator to start a crawl for one or both domains, a selected sitemap, a URL subset, or a diagnostic scope.
- Retry/recovery: requeue failed/interrupted work according to bounded retry rules; preserve the original job and crawl references.
- Backpressure: stagger the two domains and expensive page-rendering/Lighthouse work to protect production websites and the backend.
- Scheduling must use the timezone configured explicitly for reports and operations. Store timestamps in UTC and render report times in the chosen user-facing timezone.
- Store the schedule definition and next due time durably. A process restart must not reset the schedule or cause duplicate runs.
- Provide a distributed lock or scheduler leader mechanism when multiple replicas are possible.
- Add per-domain crawl limits, maximum depth, concurrency, delay, rendering budget, exclusions, and request headers/user-agent policy, all configurable and visible to operators.
- Crawl only public, authorized first-party content; identify the crawler honestly and honor robots and applicable site policies. Do not overload the live sites.

A run must have a unique ID, domain ID, start/end timestamps, crawl type, configuration revision, discovered/processed/skipped/failed counts, issue totals by severity, and a final state. A partial crawl must be labeled partial, never falsely reported as complete.

## 5. TECHNICAL SEO AUDIT ENGINE

Implement or integrate checks for the following categories at minimum.

### 5.1 Crawlability and indexation
- robots.txt syntax, reachability, and rules relevant to discovered pages.
- Sitemap validity, freshness, URL status, canonical consistency, language alternates, duplicate entries, and unsupported URLs.
- HTTP status codes including success, redirects, client errors, server errors, timeout, DNS/TLS failures.
- Redirect chains, loops, excessive hops, inconsistent HTTP/HTTPS, and hostname variants.
- meta robots and X-Robots-Tag directives.
- Canonical target existence, self-canonical behavior, cross-domain canonicals, conflicts, and non-indexable canonical targets.
- Internal links to redirects, 4xx/5xx pages, noindex pages, and out-of-scope URLs.
- Orphan pages and pages absent from sitemaps.
- Indexability decision matrix, including blocked, noindex, canonicalized, redirected, duplicate, and thin/low-value pages.

### 5.2 On-page and content signals
- Title existence, uniqueness, duplication, truncation risk, relevance, and language.
- Meta description existence, duplication, length guidance, and content relevance.
- H1 presence, count, hierarchy, and consistency with page intent.
- Heading outline and semantic structure.
- Main content visibility, text-to-template balance, empty/near-empty pages, duplicated sections, and repeated boilerplate.
- Image loading, descriptive alt text, missing dimensions where relevant, and oversized assets.
- Descriptive internal anchor text, broken anchors, and links hidden from normal navigation.
- Open Graph and social metadata consistency where applicable.
- Correct language metadata, Persian text encoding, directionality, and English/Persian content mismatch.

### 5.3 Structured data and trust signals
- Validate JSON-LD and other supported structured data syntactically and semantically.
- Recommend schema types only when supported by visible, truthful page content (for example Organization, WebSite, WebPage, Article, BreadcrumbList, SoftwareApplication, Product, or other relevant types).
- Never fabricate ratings, reviews, authors, offers, availability, prices, testimonials, addresses, awards, or business attributes.
- Detect missing or contradictory organization identity, brand naming, contact information, authorship, and entity references.
- Monitor structured-data validation warnings/errors and changes over time.

### 5.4 Performance and user experience
- Measure representative page performance using Lighthouse or PageSpeed Insights where available, and distinguish lab measurements from field data.
- Track Core Web Vitals when reliable field data is available: LCP, INP, CLS, and related diagnostics.
- Include mobile usability and mobile rendering checks.
- Identify blocking assets, large images, unnecessary scripts, excessive requests, caching problems, font loading issues, and page-specific performance regressions.
- Sample performance checks at a bounded cadence; do not run expensive Lighthouse audits on every URL every hour.
- Preserve measurement date, test location/device profile, and data source so comparisons are meaningful.

### 5.5 Security and transport as technical prerequisites
- Validate HTTPS, certificate validity, mixed content, insecure resource references, and redirect behavior.
- Surface security-related technical issues that affect trust or crawling, without changing security policy or credentials as part of an SEO fix.

## 6. GEO — GENERATIVE ENGINE OPTIMIZATION

Evaluate how clearly, consistently, and accurately IBO-TS can be understood and referenced by generative search and AI-answer systems.

At minimum:
- Inspect public machine-readable information and AI crawler access signals, including robots directives and any existing llms.txt or equivalent files. Do not create or modify llms.txt automatically merely because it is fashionable; first determine whether it is useful, accurate, maintainable, and consistent with the site's actual public content.
- Check whether brand identity, product purpose, official domains, features, terminology, pricing descriptions, support details, and organization references are consistent across both websites.
- Detect conflicting brand statements, outdated facts, ambiguous product descriptions, unsupported superlatives, and claims that could mislead AI answer systems.
- Assess entity clarity: what IBO-TS is, who it serves, what its software does, which official domains belong to it, and how the English and Persian versions relate.
- Evaluate page structure for extractable, self-contained explanations, meaningful headings, clear definitions, evidence-backed statements, and direct answers to genuine user questions.
- Review authoritative source references, author/editor accountability where relevant, publication/update dates, and discoverable contact/support information.
- Detect content that is technically crawlable but difficult for retrieval systems to interpret.
- Track AI crawler access evidence only from reliable logs or verifiable sources; never claim that a specific AI system indexed or cited a page without evidence.
- Produce recommendations that improve factual clarity, source quality, entity consistency, and retrievability without keyword stuffing or fabricated authority.

## 7. AEO — ANSWER ENGINE OPTIMIZATION

Evaluate readiness for classic search answer features and answer-oriented search experiences:
- Identify the genuine questions each page answers and the primary intent of the page.
- Recommend concise, accurate answer passages followed by supporting detail where appropriate.
- Assess FAQ, how-to, comparison, glossary, documentation, and step-by-step content opportunities based on real user intent.
- Validate structured data eligibility and implementation against current search-engine policies before recommending it. Do not promise rich results or special placement.
- Detect vague, duplicated, unsupported, contradictory, or outdated answers.
- Ensure Persian answers are natural Persian and English answers are natural English; do not machine-translate technical terms blindly.
- Ensure answer content is accessible in the initial or rendered page content and is not hidden in a way that prevents reliable discovery.
- Connect answer recommendations to real product documentation and actual capabilities. Do not invent platform features.
- Prioritize answers that reduce user confusion about subscriptions, platform functions, risk controls, automated trading, supported exchanges, account connections, and product limitations.

## 8. SEO / GEO / AEO AGENT TEAM AND WORKFLOW

Create distinct specialist responsibilities with explicit ownership, shared evidence standards, and a coordinated workflow. At minimum:

1. Technical SEO Crawler Agent — URL discovery, crawl execution, response/status data, robots, sitemaps, canonicals, redirects, internal links, and crawl completeness.
2. On-Page SEO Agent — titles, descriptions, headings, content structure, duplication, image metadata, internal linking, and page intent.
3. GEO Agent — entity clarity, AI discoverability, machine readability, factual consistency, authority signals, and generative retrieval readiness.
4. AEO Agent — direct-answer quality, question intent, answer structure, FAQ/how-to/glossary opportunities, and schema-policy checks.
5. Analytics and Search Performance Agent — GSC, GA4, Cloudflare and other verified analytics data, trends, query/page performance, landing-page changes, and measurement integrity.
6. Indexation and Sitemap Agent — submitted/discovered/indexed signals where available, sitemap coverage, canonical discrepancies, and indexation-change monitoring.
7. Performance and UX Agent — Lighthouse/PageSpeed, Core Web Vitals, mobile checks, and regressions.
8. QA / Evidence Agent — validates findings, removes duplicates/false positives, checks source evidence, and ensures recommendations are reproducible.
9. Remediation Planner Agent — ranks fixes by impact, confidence, effort, dependencies, and risk; prepares implementation plans.
10. Telegram Reporting Agent — generates separate, readable, domain-aware reports and delivery status.
11. Supervisor / Orchestrator — schedules work, dispatches agents, enforces policy, resolves dependencies, watches service health, and records task outcomes.

Agents may be implemented as deterministic modules, services, or model-assisted workers, but their names and responsibilities must remain distinct in logs and reports. The system must not invent agent execution or claim that a specialist ran unless its task actually executed and produced recorded output.

Use a staged workflow:
- Discovery and crawl evidence.
- Technical analysis.
- SEO/GEO/AEO interpretation.
- Independent QA and evidence validation.
- Severity/impact prioritization.
- Recommendation and remediation planning.
- Controlled implementation where authorized.
- Post-change recrawl and before/after comparison.
- Reporting and archival.

Every finding must include domain, URL, category, severity, evidence, first-seen time, last-seen time, recurrence count, confidence, recommended action, and current status. Group duplicates into a canonical issue while preserving every affected URL.

## 9. ANALYTICS AND SEARCH DATA — CURRENT AND HISTORICAL

Connect each domain to the correct verified analytics/search property. Do not infer property IDs or connect one domain's property to the other.

### 9.1 Google Search Console
- Discover and verify the actual available properties for ibo-ts.com and ibo-ts.ir.
- Connect using the least-permission authorization actually required.
- Retrieve available query, page, country, device, search appearance, click, impression, CTR, and position data supported by the API and property permissions.
- Respect API limits, data delays, aggregation constraints, anonymization, and reporting windows.
- Store dated snapshots and synchronization watermarks. Preserve historical periods available through the official API.
- Compare date ranges and detect meaningful changes in clicks, impressions, CTR, position, top queries, top pages, country, and device.
- Distinguish Search Console metrics from crawler-derived measurements.

### 9.2 Google Analytics 4
- Identify the real GA4 property/stream for each domain and validate hostname filtering.
- Retrieve available sessions, users, engaged sessions, engagement, events, conversions/key events, landing pages, source/medium, and device dimensions supported by the account and API.
- Never mix the English and Persian site metrics because of an incorrectly configured shared property or hostname filter.
- Preserve daily historical snapshots and synchronize incrementally without double-counting.
- Identify landing-page engagement and conversion trends, but do not assert causal explanations without evidence.

### 9.3 Cloudflare analytics and edge data
- Inspect available Cloudflare zones and analytics products for each domain.
- Use only the APIs and datasets genuinely enabled for the account. Distinguish Cloudflare Web Analytics, zone analytics, Workers analytics, and any other data source.
- Record availability windows, aggregation levels, and limitations; do not claim a historical series exists if the provider does not expose it.
- Track available requests, bandwidth, status codes, cache behavior, geography, and bot/crawler observations where supported and authorized.
- Do not expose Cloudflare tokens or sensitive account data in logs or reports.

### 9.4 Other sources
- Evaluate Bing Webmaster Tools or other search-performance data only when the property can be verified and authorized.
- Allow future analytics adapters without requiring a redesign.
- Record the source, property, dimensions, date range, retrieval time, freshness, and completeness for every metric.
- If historical data is not available from a provider, mark the earliest available date and start building a reliable history; do not manufacture or backfill guessed numbers.

### 9.5 Unified analysis
Correlate crawl changes with search and analytics changes cautiously. Highlight coincident events and candidate explanations, not unsupported causation. Maintain separate per-domain dashboards and an optional combined executive summary.

## 10. TELEGRAM REPORTING — SEPARATE SEO / GEO / AEO IDENTITY

Integrate with the existing authorized IBO-TS Telegram reporting mechanism where it is technically appropriate. Inspect the current Telegram bot/client setup and reuse established conventions. Do not create duplicate bots or alter unrelated notification flows without evidence that it is necessary.

The reports must visibly identify the responsible stream and domain. At minimum create separate report sections or messages titled:

- IBO-TS | SEO REPORT
- IBO-TS | GEO REPORT
- IBO-TS | AEO REPORT

Include clear domain identifiers:
- ibo-ts.com — INTERNATIONAL / EN
- ibo-ts.ir — PERSIAN / FA

At the end of each scheduled run, send a concise executive summary and a detailed report or dashboard link when available. Include:
- Run ID, crawl type, domain, start/end time, and whether the run completed or was partial.
- URLs discovered, crawled, skipped, failed, and newly discovered.
- Critical/high/medium/low issue counts and the most important changes.
- New issues, resolved issues, recurring issues, and regressions.
- Indexability, sitemap, canonical, hreflang, redirect, and broken-link highlights.
- SEO, GEO, and AEO findings separately.
- Search/analytics changes with date range and data source.
- Performance/Core Web Vitals status where measured.
- Recommended next actions, impact, confidence, and owner/status.
- Data freshness and any integration failures or missing sources.

Notification policy:
- Send a completion report after scheduled runs.
- Send immediate alerts for critical availability/indexation failures, major crawl regressions, persistent worker/scheduler/storage failure, and repeated analytics synchronization failure.
- Avoid spamming: deduplicate alerts, apply sensible cooldowns, and send recovery notices after a failure clears.
- Store delivery attempts, Telegram message identifiers when available, delivery status, retry state, and final error details.
- A Telegram outage must never stop crawling or destroy reports. Queue messages durably and retry.
- Never expose API tokens, bot tokens, cookies, passwords, private account details, or raw secrets in Telegram messages.

## 11. DASHBOARD, STATUS, AND OPERATOR CONTROL

Provide a practical operator-facing status interface, integrated with the existing IBO-TS admin conventions where safe, or a separate protected internal dashboard if that is cleaner. It must not be publicly exposed without suitable access control.

At minimum expose:
- Current supervisor health and last heartbeat.
- Worker/scheduler/queue/database/analytics/Telegram component health.
- Next scheduled run by domain and crawl type.
- Active, queued, failed, retrying, completed, and dead-letter jobs.
- Last successful crawl and its completeness for each domain.
- Historical crawl list and crawl-diff views.
- URL inventory and issue filters by domain/category/severity/status.
- Issue detail with evidence, affected URL, history, confidence, and recommendation.
- Search/analytics history, freshness, and source property information.
- Telegram delivery status.
- Schedule configuration supporting 1/4/6-hour intervals.
- Safe manual run controls for an authorized operator.
- Configuration revision and audit log for operator changes.

Do not expose secret values in dashboard responses. Display whether a credential is configured and whether its connection test succeeded, not the secret itself.

## 12. REMEDIATION AND AUTONOMOUS FIX POLICY

The system must do more than list problems: it must produce prioritized, actionable repair plans and support a controlled remediation loop.

Classify actions:
- Read-only finding: no change.
- Recommendation: human-readable proposed change.
- Safe reversible fix: may be automated only when the target, expected result, backup, rollback, and validation are clear.
- High-impact or ambiguous fix: require explicit owner review/approval before applying.

Never automatically alter content, canonical strategy, redirect maps, robots.txt, sitemap policy, pricing, legal statements, product claims, authentication, payment flows, trading functions, risk controls, exchange integrations, customer data, or production secrets merely because a model recommends it.

Before any permitted write:
1. Capture the current state and create a recoverable backup/diff.
2. Validate target paths and exact scope.
3. Confirm the change is limited to the intended SEO-related surface.
4. Apply the smallest reversible change.
5. Run relevant lint/tests/build checks.
6. Validate the public result and recrawl the affected URLs.
7. Record who/what initiated it, evidence, old/new values, approval, validation, and rollback reference.
8. Roll back automatically when defined validation fails.

Avoid keyword stuffing, doorway pages, hidden text, deceptive structured data, fake reviews, fabricated expertise, fake citations, automated mass content generation without factual review, or any tactic that undermines user trust or search-engine policies.

## 13. IBO-TS PRODUCT AND BUSINESS ACCURACY

The crawler and agents must understand that IBO-TS is a trading-analysis and trading-tools subscription platform. Use the actual product and repository as the source of truth for feature descriptions.

Keep English and Persian versions semantically aligned while preserving natural language and market terminology. Audit real pages for:
- Multi-timeframe market analysis.
- Market structure and technical analysis.
- Risk management and position/leverage control.
- AI support and analysis assistance.
- Filters, dashboards, signals, and journals where they exist.
- Automated trading robot functionality only as verified by the live product and documentation.
- Futures trading wording where accurate.
- Subscription plans, add-ons, affiliate program rules, supported exchanges, account connections, and platform limitations.

Do not claim guaranteed profits, certain returns, risk-free trading, guaranteed accuracy, guaranteed signals, or unsupported capabilities. Prefer accurate, transparent, evidence-backed descriptions. Do not invent supported exchanges, features, app-store availability, certifications, partnerships, user counts, testimonials, or performance statistics.

## 14. STRICT PROTECTION OF EXISTING IBO-TS SYSTEMS

This work is an SEO/GEO/AEO initiative. Protect the rest of IBO-TS.

- Do not change trading analyzer logic, strategy rules, signal generation, scanner algorithms, market data processing, order execution, risk calculations, exchange adapters, leverage/margin behavior, customer balances, authentication, payment processing, subscriptions, or financial records as part of this task.
- Do not change working production backend behavior merely to make the crawler easier to host.
- Keep the SEO Supervisor isolated from latency-sensitive trading and API paths.
- Do not delete, rename, rewrite, or disable unrelated repository directories, workflows, services, environment variables, secrets, or user data.
- Do not reset or force-push the production branch.
- Do not overwrite or rotate existing secrets as a side effect.
- Reuse the current Railway backend and Cloudflare website architecture as observed, not as assumed. Verify actual service mappings before deployment.
- Keep all environment-specific values in the correct secret/configuration mechanism. Never commit credentials.
- Do not put secret values in source code, logs, task reports, Telegram, GitHub commits, or dashboard output.
- Never make a production change without knowing its exact target and rollback path.
- Keep the existing app available during crawler installation and testing.

## 15. DEPLOYMENT AND OPERATIONS

Deploy the SEO Supervisor as its own Railway service/process using the existing authorized IBO-TS Railway context after inspecting the actual project and service mapping.

Required deployment artifacts may include a service-specific Dockerfile or start command, dependency manifest, environment template with names only, health/readiness endpoints or command, database migrations, scheduler configuration, worker configuration, and operational documentation. Keep these artifacts scoped to the SEO Supervisor.

Deployment sequence:
1. Baseline and dependency inspection.
2. Local or isolated development verification.
3. Database migration dry-run and backup plan.
4. Build and automated tests.
5. Staging/preview validation where available.
6. Deploy the independent worker service.
7. Verify process startup, readiness, database connection, scheduler registration, and Telegram connection.
8. Start a bounded test crawl for each domain.
9. Validate stored results, history, and report contents.
10. Enable the production schedule only after successful validation.
11. Observe at least one real scheduled execution and its report path before declaring operational completion.

Use resource limits and concurrency appropriate to the actual Railway plan and observed workloads. Do not assume unlimited CPU, memory, execution time, or storage. Prevent crawling from exhausting resources needed by the primary API.

The service must expose documented operator commands or protected controls for health, status, one-time crawl, retry, schedule inspection, and safe shutdown. Commands must not require OpenCode to remain running.

## 16. RESILIENCE, SELF-MONITORING, AND RECOVERY

The supervisor must monitor the health of its own components and the external dependencies required for work.

Monitor at least:
- SEO Supervisor process and heartbeat.
- Scheduler tick freshness and next-run registration.
- Queue depth, oldest pending job, stuck leases, retry counts, dead-letter jobs.
- Crawler worker availability and crawl progress.
- Database connection, migration compatibility, and storage capacity.
- Analytics connector authorization, last successful sync, freshness, quota/API errors.
- Telegram connection, queued messages, and last delivery.
- Both public domains' reachability and representative page availability.

Recovery behavior:
- Recover interrupted jobs from durable checkpoints.
- Reclaim expired worker leases.
- Resume or safely restart incomplete crawls without corrupting history.
- Retry transient provider/network errors with backoff.
- Alert on persistent or critical failures.
- Send a recovery notification when service health returns.
- Do not create endless restart loops or duplicate crawl storms.
- If a provider is down, continue independent tasks and mark only the affected integration as degraded.
- If Telegram is unavailable, retain messages for later delivery.
- If analytics is unavailable, continue crawls and preserve sync watermarks.
- If the database is unavailable, fail readiness and avoid reporting that jobs or findings were safely stored.

## 17. TESTING AND ACCEPTANCE — PROOF REQUIRED

Create automated unit, integration, and operational tests. Include mocks for external providers but also perform controlled live verification against the actual authorized domains and connected accounts when possible.

### 17.1 Functional tests
- Both domain profiles initialize and remain isolated.
- Each sitemap is discovered and parsed.
- Internal URL discovery covers sitemap and link sources.
- Scope and normalization prevent cross-domain leakage and infinite query URLs.
- Status codes, redirects, canonicals, hreflang, robots, metadata, structured data, content, and internal links are recorded.
- Incremental, daily full, weekly deep, and manual jobs are registered and dispatched correctly.
- Search Console, GA4, and Cloudflare adapters store source-tagged records and watermarks when connected.
- Telegram messages use separate SEO/GEO/AEO identities and correct domain labels.
- Crawl diffs correctly show new, resolved, changed, and recurring issues.
- Dashboard data matches durable database records.

### 17.2 Persistence and recovery tests
- Create queued, active, and completed jobs; restart the worker and confirm state is coherent.
- Interrupt a crawl mid-run and confirm it resumes or restarts safely with an accurate partial/completed status.
- Restart the database connection or simulate a transient database failure and verify readiness/health transitions.
- Confirm crawl history, issue history, analytics snapshots, schedules, and report history survive service redeploys.
- Confirm retries are bounded and dead-letter jobs remain inspectable.
- Confirm scheduler locks prevent duplicate runs.

### 17.3 Independence tests — mandatory
- Start the SEO Supervisor in Railway and confirm it is healthy.
- Close or disconnect OpenCode completely. The production service must continue operating.
- Shut down the development computer or browser session. The production service must continue operating.
- Restart/redeploy the primary IBO-TS backend without intentionally stopping the independent SEO service; verify the crawler remains healthy or recovers automatically according to the actual deployment behavior.
- Restart/redeploy the SEO service itself; verify it reinitializes, recovers durable jobs, and retains the schedule and historical data.
- Confirm that no OpenCode process, IDE terminal, local machine, Colab runtime, or browser session is required for scheduled execution.
- Confirm the primary API remains responsive during a bounded crawl.

### 17.4 Live acceptance checks
For ibo-ts.com and ibo-ts.ir separately:
- Verify reachability, robots.txt, sitemap discovery, canonical host, representative URLs, page language, and crawl scope.
- Execute at least one successful bounded crawl on each domain.
- Verify stored page results and findings are attributed to the correct domain.
- Verify analytics connection status and actual data freshness for each configured property.
- Verify one Telegram report for each required report stream or clearly record why a stream had no findings to report.
- Verify at least one real scheduled trigger or demonstrate the scheduler's actual durable next-run execution path in production.
- Verify that a service restart does not erase crawl history or schedule.

### 17.5 Final acceptance gates
Do not declare completion unless all applicable gates pass:
1. Correct source project evaluated and license recorded.
2. Production service deployed independently of OpenCode.
3. Worker and scheduler start automatically.
4. Both domains have independent complete configurations.
5. The 1/4/6-hour interval choices work and the selected default is visible.
6. Daily full and weekly deep schedules are durable.
7. Persistent storage and restart recovery are verified.
8. Technical SEO, GEO, and AEO workflows have real implementations.
9. Analytics adapters are connected or their exact missing authorization is documented; no fabricated data.
10. Telegram reporting is verified or a precise external blocker is recorded.
11. Health monitoring, dashboard/status, logs, retries, and recovery are operational.
12. The primary IBO-TS application remains unaffected.
13. Automated tests and live domain checks pass.
14. OpenCode-disconnection independence test passes.
15. Evidence, configuration references, deployment identifiers, and an operator runbook are delivered.

## 18. REQUIRED DELIVERY REPORT

At the end, provide a precise implementation report containing:

- Exact GitHub repositories and commits used; fork URL and upstream reference.
- Files created/changed and their purpose.
- Actual service name, Railway project/service identifiers, deployment identifier, start command, and health result.
- Database type, migration version, durable tables, backup/restore method, and retention policy.
- Active crawl interval, timezone, next scheduled executions, daily full schedule, and weekly deep schedule.
- Crawl results for each domain: run ID, timestamps, completeness, URL counts, and issue counts.
- Analytics providers connected per domain, property identifiers in safely masked form, last successful sync, and available history start dates.
- Telegram report identities and last delivery evidence.
- Dashboard/status URL or operator command, with access requirements.
- Test commands and pass/fail results, including the mandatory OpenCode-offline and restart tests.
- Known limitations, external authorizations still needed, and exact next actions.
- Rollback instructions and responsible service ownership.

Never replace evidence with statements such as “everything is done,” “all sites are fully optimized,” or “the crawler is running” without verifiable results. Clearly separate implemented, deployed, tested, and pending items.

## 19. EXECUTION ORDER FOR OPENCODE

Execute in this order and keep a task checklist with evidence:

PHASE 0 — Repository and production discovery  
PHASE 1 — Scrawly source validation, license review, and fork/import  
PHASE 2 — Architecture and dependency mapping  
PHASE 3 — Durable schema, migrations, and domain profiles  
PHASE 4 — Crawler engine, scope controls, and URL inventory  
PHASE 5 — Persistent scheduler, job queue, and independent worker  
PHASE 6 — Technical SEO analysis and crawl diff engine  
PHASE 7 — GEO and AEO specialist workflows  
PHASE 8 — Search Console, GA4, Cloudflare, and historical analytics adapters  
PHASE 9 — Telegram report streams and delivery queue  
PHASE 10 — Dashboard, health, logs, and operator controls  
PHASE 11 — Controlled remediation workflow  
PHASE 12 — Railway deployment and service lifecycle configuration  
PHASE 13 — Functional, integration, persistence, recovery, and live tests  
PHASE 14 — OpenCode-offline independence test  
PHASE 15 — Final evidence report and operational handover

At each phase:
- Inspect before editing.
- Make the smallest coherent change.
- Preserve unrelated working behavior.
- Run relevant tests.
- Record exact evidence and changed paths.
- Do not mark a phase complete merely because files were created.
- Stop and report a genuine blocker rather than silently bypassing it or inventing a result.
- Continue all safe, independent tasks while an external authorization is pending.

## 20. FINAL OPERATING PRINCIPLE

The desired final architecture is:

OPENCode = development / repository inspection / implementation / maintenance interface.

IBO-TS SEO SUPERVISOR = independent, persistent, production runtime.

The SEO Supervisor must continuously serve both official IBO-TS domains, maintain durable crawl and analytics history, execute its configured 1/4/6-hour incremental schedule plus daily full and weekly deep audits, coordinate distinct SEO/GEO/AEO specialists, send separate Telegram reports, recover after restarts, and prove that it remains operational without OpenCode.

Implement this real system in the existing IBO-TS ecosystem. Do not confuse a committed prompt, a local process, a desktop crawler, a read-only MCP tool, or a successful deployment event with the completed production service.
