#!/usr/bin/env python3
"""One-shot, fail-closed Railway Cron worker for read-only OpenCode audits."""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.github.com"
MAX_OUTPUT = 120_000
SAFE_ID = re.compile(r"^[A-Z]{3}-[0-9]{3}$")


class WorkerError(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(event: str, **fields: object) -> None:
    # Never print environment values, request headers, or subprocess environments.
    safe = {"timestamp": utc_now(), "event": event, **fields}
    print(json.dumps(safe, ensure_ascii=False), flush=True)


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise WorkerError(f"Missing required variable: {name}")
    return value


def api_request(method: str, url: str, token: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "IBO-TS-ReadOnly-Audit-Worker",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read()
            return json.loads(raw.decode()) if raw else {}
    except urllib.error.HTTPError as exc:
        # Do not log response bodies: they may contain private repository data.
        raise WorkerError(f"GitHub API returned HTTP {exc.code}") from None
    except Exception as exc:
        raise WorkerError(f"GitHub API request failed: {type(exc).__name__}") from None


def contents_url(repo: str, path: str, branch: str) -> str:
    quoted = urllib.parse.quote(path, safe="/")
    return f"{API}/repos/{repo}/contents/{quoted}?ref={urllib.parse.quote(branch, safe='')}"


def get_text(repo: str, path: str, branch: str, token: str) -> tuple[str, str]:
    obj = api_request("GET", contents_url(repo, path, branch), token)
    if obj.get("encoding") != "base64" or not obj.get("content"):
        raise WorkerError(f"Unexpected GitHub contents response for {path}")
    return base64.b64decode(obj["content"]).decode("utf-8"), obj["sha"]


def put_text(repo: str, path: str, branch: str, token: str, content: str, message: str, sha: str | None) -> None:
    body = {
        "message": message,
        "content": base64.b64encode(content.encode("utf-8")).decode("ascii"),
        "branch": branch,
    }
    if sha:
        body["sha"] = sha
    url = f"{API}/repos/{repo}/contents/{urllib.parse.quote(path, safe='/')}"
    api_request("PUT", url, token, body)


def extract_repo(repo: str, branch: str, token: str, target: Path) -> Path:
    url = f"{API}/repos/{repo}/tarball/{urllib.parse.quote(branch, safe='')}"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "IBO-TS-ReadOnly-Audit-Worker",
    })
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            archive = response.read()
    except Exception as exc:
        raise WorkerError(f"Private repository download failed: {type(exc).__name__}") from None

    tar_path = target / "source.tar.gz"
    tar_path.write_bytes(archive)
    root = target / "repo"
    root.mkdir()
    try:
        with tarfile.open(tar_path, "r:gz") as tf:
            members = tf.getmembers()
            # Reject absolute paths, traversal, links, and special files.
            for member in members:
                p = Path(member.name)
                if p.is_absolute() or ".." in p.parts or not (member.isfile() or member.isdir()):
                    raise WorkerError("Repository archive contains an unsafe entry")
            tf.extractall(root, members=members)
    except WorkerError:
        raise
    except Exception as exc:
        raise WorkerError(f"Repository archive extraction failed: {type(exc).__name__}") from None
    roots = [p for p in root.iterdir() if p.is_dir()]
    if len(roots) != 1:
        raise WorkerError("Unexpected repository archive layout")
    return roots[0]


def parse_pending_task(queue: str, allowlist: set[str]) -> tuple[str, str] | None:
    for line in queue.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        task_id, _priority, status, task, _output = cells[:5]
        if SAFE_ID.fullmatch(task_id) and status == "PENDING" and task_id in allowlist:
            return task_id, task
    return None


def update_task_status(queue: str, task_id: str, status: str) -> str:
    lines = queue.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("|") and f"| {task_id} |" in line:
            lines[i] = re.sub(r"\|\s*PENDING\s*\|", f"| {status} |", line, count=1)
            return "\n".join(lines) + "\n"
    raise WorkerError(f"Queue row not found for {task_id}")


def main() -> int:
    token = required("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY", "ibo-ts/IBO-TS").strip()
    branch = os.environ.get("AUDIT_BRANCH", "audit/opencode-debug-handoff-2026-12-17").strip()
    allowlist = {x.strip() for x in os.environ.get("TASK_ALLOWLIST", "AUD-001").split(",") if x.strip()}
    if not allowlist or any(not SAFE_ID.fullmatch(x) for x in allowlist):
        raise WorkerError("TASK_ALLOWLIST contains an invalid task ID")
    if allowlist != {"AUD-001"}:
        raise WorkerError("Only AUD-001 is enabled in this initial read-only release")
    model = required("OPENCODE_MODEL")
    timeout = min(max(int(os.environ.get("MAX_RUNTIME_SECONDS", "1200")), 60), 1800)

    queue_path = "OPENCODE_DEBUG_AUDIT/COMMAND_QUEUE.md"
    queue, queue_sha = get_text(repo, queue_path, branch, token)
    selected = parse_pending_task(queue, allowlist)
    if not selected:
        log("idle", status="NO_ALLOWLISTED_PENDING_TASK")
        return 0
    task_id, task_description = selected
    claimed_queue = update_task_status(queue, task_id, "IN_PROGRESS")
    put_text(repo, queue_path, branch, token, claimed_queue, f"audit: claim {task_id}", queue_sha)
    log("task_claimed", task_id=task_id, status="IN_PROGRESS")

    run_id = f"{task_id}-{int(time.time())}"
    try:
        with tempfile.TemporaryDirectory(prefix="ibots-audit-") as tmp:
            workspace = extract_repo(repo, branch, token, Path(tmp))
            prompt = (
                f"Read OPENCODE_DEBUG_AUDIT/README.md, ORCHESTRATOR.md, and COMMAND_QUEUE.md. "
                f"Perform exactly this read-only task: {task_id}: {task_description}. "
                "For AUD-001, generate a complete tracked-file inventory using only read-only "
                "inspection and create the contents of REPORTS/FILE_COVERAGE.md in your response. "
                "Classify every tracked path as reviewed, pending review, or generated/vendor with a reason. "
                "Do not modify files, inspect secret values, read .env files, or inspect live credentials. "
                "Do not access any production service, user data, trading endpoint, or exchange API. "
                "Return ONLY the complete Markdown report content. If you cannot complete the task, "
                "return a Markdown blocker report and clearly state what was not inspected."
            )
            child_env = {k: v for k, v in os.environ.items() if k not in {"GITHUB_TOKEN"}}
            child_env["OPENCODE_CONFIG"] = "/worker/opencode.jsonc"
            command = ["opencode", "run", "--standalone", "--agent", "auditor", "--model", model, prompt]
            result = subprocess.run(
                command,
                cwd=workspace,
                env=child_env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            output = (result.stdout or "").strip()
            if result.returncode != 0:
                raise WorkerError(f"OpenCode exited with code {result.returncode}")
            if not output:
                raise WorkerError("OpenCode returned an empty report")
            report = output[:MAX_OUTPUT] + ("\n\n> Output truncated by worker.\n" if len(output) > MAX_OUTPUT else "")
            report_path = "OPENCODE_DEBUG_AUDIT/REPORTS/FILE_COVERAGE.md"
            put_text(repo, report_path, branch, token, report + "\n", f"audit: report {task_id}", None)

        # Re-fetch before update to detect concurrent edits; never overwrite stale SHA.
        latest_queue, latest_sha = get_text(repo, queue_path, branch, token)
        done_queue = update_task_status(latest_queue, task_id, "DONE")
        put_text(repo, queue_path, branch, token, done_queue, f"audit: complete {task_id}", latest_sha)

        event_path = "OPENCODE_DEBUG_AUDIT/LOGS/agent-events.jsonl"
        try:
            events, event_sha = get_text(repo, event_path, branch, token)
        except WorkerError:
            events, event_sha = "", None
        event = {
            "timestamp": utc_now(),
            "run_id": run_id,
            "task_id": task_id,
            "event": "task_completed",
            "status": "DONE",
            "branch": branch,
            "report_path": report_path,
            "commit_sha": None,
            "tests_summary": "read-only inventory; no source code modified",
            "blocker": None,
        }
        put_text(repo, event_path, branch, token, events + json.dumps(event) + "\n", f"audit: log {task_id}", event_sha)
        log("task_completed", task_id=task_id, report_path=report_path)
        return 0
    except Exception as exc:
        log("task_blocked", task_id=task_id, error=str(exc))
        # Leave IN_PROGRESS for human inspection; never auto-retry a partially completed task.
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        log("worker_failed", error=str(exc))
        sys.exit(1)
