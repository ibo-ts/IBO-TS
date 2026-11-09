---
name: myket-expert-remediation
description: Ingests expert review feedback from Myket notification bell, categorizes defects, and applies atomic code fixes.
---

# Myket Expert Review Feedback Remediation Skill

## Purpose
When the Myket app review team rejects an APK or requests changes via the notification bell in the developer console:
1. Ingest notification body and header.
2. Parse specific objection keywords (Permissions, In-App Billing, Financial Risk, TargetSDK, Play Protect).
3. Identify relevant source files in `android/` or `backend/`.
4. Apply surgical edits to meet Myket regulations.
5. Record changes in remediation history and notify the developer.

## Usage Guide
- Tool `myket_notifications_fetch`: Checks for new notifications or alerts.
- Tool `myket_record_review_comment`: Manually ingest reviewer objection comments from the console.
- Tool `myket_auto_remediate`: Apply surgical code and config corrections.

