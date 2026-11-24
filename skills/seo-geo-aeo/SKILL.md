---
name: seo-geo-aeo
description: Production SEO, GTM, Generative Engine Optimization (GEO), Answer Engine Optimization (AEO), and GA4 Measurement Protocol verification suite for IBO-TS.
version: 1.0.0
author: IBO-TS Multi-Agent Architecture
license: MIT
platforms: [linux, windows]
metadata:
  hermes:
    tags: [seo, geo, aeo, gtm, ga4, analytics, traffic, crawlers, perplexity, chatgpt]
    category: growth-and-analytics
    requires_toolsets: [terminal, file]
environments:
  - local
---

# IBO-TS SEO, GTM, GEO & AEO Verification & Growth Skill

This skill provides operational verification tools, automated audit routines, and generative engine optimization (GEO/AEO) capabilities for Hermes specialist agents (`strategic-planner`, `orchestrator`, `frontend-engineer`, `qa-lead`).

## When to Use
Use this skill when:
- Verifying Google Tag Manager (GTM) dual-domain container tags (`GTM-5SGSGT9M` on `.ir` and `GTM-NKM4X3ZS` on `.com`).
- Testing server-side Google Analytics 4 (GA4) Measurement Protocol events via live Google debug endpoints.
- Auditing XML sitemaps and ensuring strict cross-domain isolation (`sitemap.ir.xml` vs `sitemap.xml`).
- Inspecting Schema.org JSON-LD structured data graphs (`Organization`, `FinancialService`, `SoftwareApplication`, `FAQPage`, `WebSite`).
- Monitoring and simulating AI search engine crawlers (`ChatGPT-User`, `PerplexityBot`, `ClaudeBot`, `Google-Extended`).
- Formulating autonomous traffic growth ideation proposals for the Strategic Council.

## Operational CLI Commands

### 1. Full Multi-Domain Diagnostic Audit
Run comprehensive verification across GTM, GA4, Sitemaps, Schemas, and AI crawlers:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --check-all
```

### 2. Live GA4 Measurement Protocol Verification
Test event delivery directly against Google's live debug endpoint:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --check-ga4
```

### 3. GTM Container Presence Check
Verify that explicit static script tags are properly injected in all HTML entry points:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --check-gtm
```

### 4. Sitemaps & Cross-Domain Isolation Audit
Ensure zero cross-domain `<loc>` leaks between Iran and Global domains:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --check-sitemaps
```

### 5. GEO & AEO High-Density Facts & Schemas
Inspect Schema.org JSON-LD graphs and direct answers for LLM ingestion:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --check-geo-aeo
```

### 6. AI Crawler Detection Simulation
Verify that requests from OpenAI, Perplexity, Anthropic, and Google crawlers are recognized in real time:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --simulate-crawlers
```

### 7. Autonomous Traffic Growth Ideation Matrix
Retrieve the latest growth roadmap, keyword clusters, and programmatic SEO plans:
```powershell
& "C:\Users\Administrator\Downloads\IBO-TS\backend\.venv\Scripts\python.exe" "C:\Users\Administrator\Downloads\IBO-TS\tools\hermes_seo_aeo_checker.py" --ideate
```

## Security & Architectural Invariants
1. **Zero-Hallucination**: Never claim external traffic spikes or Google indexation without verified network responses or GSC verification.
2. **Dual-Domain Isolation**: Keep `.ir` (Persian, RTL, Vazirmatn) strictly separated from `.com` (English, LTR, Inter).
3. **Secret Protection**: Measurement Protocol API secrets (`AIF6K...`, `nlzzn...`) must be read only from `.env` and never logged or committed in plain text.

