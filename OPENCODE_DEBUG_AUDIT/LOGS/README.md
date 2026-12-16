# Agent Logs

Append one JSON object per line to `agent-events.jsonl`. Timestamps must be UTC ISO 8601. Keep entries concise and sanitized.

Required fields:
`timestamp`, `run_id`, `task_id`, `event`, `status`, `branch`, `report_path`, `commit_sha`, `tests_summary`, `blocker`.

Never log tokens, credentials, environment values, personal data, raw user records, or unredacted production logs. Logs are audit metadata, not a place to paste terminal dumps.
