# IBO-TS V3 — Translator & Bilingual Content System

V3 starts as a separate prompt pack. V2 is closed and must remain unchanged.

## Scope of this initial V3 pack

The first V3 workstream specifies a Persian/English translation and bilingual-content system for IBO-TS:

- Persian site on the .ir domain and English site on the .com domain.
- Initial translation of approved, translatable static content, followed by incremental translation of changed content only.
- Bidirectional synchronization with explicit source ownership, revision tracking, conflict handling, and protection against translation loops.
- Gemini API as the proposed primary translation provider, subject to current official availability, pricing, rate limits, regional access, and data-policy verification.
- Translation Memory and a controlled glossary; embeddings are optional and must be justified by measured need.
- Natural Persian and native-sounding American English localization, with context-appropriate conversational language.
- Strict protection of numbers, metrics, identifiers, machine-readable values, URLs, routes, HTML structure, and private user data.

## Start here

1. Read `00_V3_MASTER_PROMPT.md`.
2. Read `01_TRANSLATOR_AND_BILINGUAL_CONTENT_SYSTEM.md`.
3. Read `TASK_QUEUE.md`.
4. Read all V3 files completely before starting any V3 implementation.
5. Audit the actual repository and runtime before proposing code changes.

## Version boundary

Do not add V3 requirements to `Prompts/IBO_TS_V2/`. Do not edit, rename, move, or rewrite V2 files. All V3 specifications, TODOs, evidence, and change logs belong under `Prompts/IBO_TS_V3/`.

## Current status

This directory contains specifications only. No translator code, API integration, credentials, production content, website configuration, or deployment has been changed by creating these documents.
