"""
drive_archiver.py — background disk-pressure relief for the scanner volume.

WHY THIS EXISTS
----------------
The scanner's persistent volume (SCANNER_DATA_DIR, e.g. /data/scanner) is
small on the current Railway plan. Several files there only ever grow
(scanner.log, rotated history snapshots). Left alone, they would eventually
fill the volume and could slow down or crash the scanner/backend.

This script runs as its own long-lived background loop, in the SAME
container as the backend (started alongside it — see backend/Procfile /
the Railway start command), and periodically:

  1. Finds "archivable" files under SCANNER_DATA_DIR — anything that is
     safe to move off the volume once it's grown large (currently just
     scanner.log; see ARCHIVABLE_PATTERNS below).
  2. Waits for a file to be "quiescent" (not modified in the last
     QUIESCENCE_SECONDS) before touching it, so it never truncates a file
     the scanner process is actively mid-write on.
  3. Once an archivable file reaches ARCHIVE_THRESHOLD_BYTES (50MB
     default), compresses it into a timestamped .tar.gz.
  4. Uploads that archive to a specific Google Drive folder using a
     Google service account (headless — no browser/OAuth flow, so this
     works unattended in production).
  5. ONLY on a confirmed-successful upload (Drive returns a file id),
     clears the local file (truncates it to empty — the owning process
     keeps running and simply continues writing from an empty file).
     If the upload fails for any reason, the local file is left
     untouched and is retried on the next cycle — data is never deleted
     before it is safely offloaded.
  6. Keeps a small running total of bytes archived in
     SCANNER_DATA_DIR/archive_stats.json, which survives restarts since
     it lives on the same persistent volume.

WHAT IS DELIBERATELY NEVER TOUCHED
-----------------------------------
detected_signals.json, api_keys.json, smart_analyzer_config.json, and
anything matching NEVER_TOUCH_PATTERNS — these are live state the backend
and scanner read on every request; archiving/clearing them would break
the dashboard, not just slim the disk.

CONFIGURATION (environment variables)
--------------------------------------
SCANNER_DATA_DIR            Directory to watch. Same value the backend
                            and scanner already use. Required.
GDRIVE_FOLDER_ID            The Google Drive folder to upload into.
                            Required. Share this folder (Editor access)
                            with the service account's client_email.
GDRIVE_SERVICE_ACCOUNT_JSON Base64-encoded content of the service
                            account's JSON key file. Required.
ARCHIVE_THRESHOLD_MB        Size threshold per file, in MB. Default 50.
ARCHIVE_CHECK_INTERVAL_SEC  How often to check, in seconds. Default 120.
ARCHIVE_QUIESCENCE_SEC      Minimum seconds since last write before a
                            file is considered safe to rotate. Default 30.

This script intentionally has no external framework dependency beyond
google-api-python-client / google-auth, which are added to
backend/requirements.txt.
"""

from __future__ import annotations

import base64
import fnmatch
import json
import logging
import os
import tarfile
import time
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [drive_archiver] %(levelname)s %(message)s",
)
log = logging.getLogger("drive_archiver")

# --- configuration -----------------------------------------------------

DATA_DIR = Path(os.environ.get("SCANNER_DATA_DIR", "/data/scanner")).resolve()
FOLDER_ID = os.environ.get("GDRIVE_FOLDER_ID", "").strip()
SERVICE_ACCOUNT_JSON_B64 = os.environ.get("GDRIVE_SERVICE_ACCOUNT_JSON", "").strip()

THRESHOLD_BYTES = int(float(os.environ.get("ARCHIVE_THRESHOLD_MB", "50")) * 1024 * 1024)
CHECK_INTERVAL_SEC = int(os.environ.get("ARCHIVE_CHECK_INTERVAL_SEC", "120"))
QUIESCENCE_SEC = int(os.environ.get("ARCHIVE_QUIESCENCE_SEC", "30"))

STATS_PATH = DATA_DIR / "archive_stats.json"

# Only these are ever candidates for archiving. Add patterns here
# deliberately — never widen this to "everything" automatically.
ARCHIVABLE_PATTERNS = [
    "scanner.log",
    "scanner.log.*",       # already-rotated-but-not-yet-uploaded copies
    "*.rotated.json",      # if the analyzer itself ever writes rotated snapshots
]

# Defence in depth: even if a pattern above is too broad, never touch these.
NEVER_TOUCH_PATTERNS = [
    "detected_signals.json",
    "live_trades.json",
    "api_keys.json",
    "smart_analyzer_config.json",
    "archive_stats.json",
    "*.lock",
]


def _is_never_touch(name: str) -> bool:
    return any(fnmatch.fnmatch(name, pat) for pat in NEVER_TOUCH_PATTERNS)


def _is_archivable(name: str) -> bool:
    if _is_never_touch(name):
        return False
    return any(fnmatch.fnmatch(name, pat) for pat in ARCHIVABLE_PATTERNS)


def _load_stats() -> dict:
    if STATS_PATH.exists():
        try:
            return json.loads(STATS_PATH.read_text(encoding="utf-8"))
        except Exception:
            log.warning("archive_stats.json unreadable, starting a fresh counter")
    return {"total_bytes_archived": 0, "archive_count": 0, "last_archive_at": None}


def _save_stats(stats: dict) -> None:
    tmp = STATS_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    tmp.replace(STATS_PATH)  # atomic on POSIX, never leaves a half-written stats file


def _quiescent_candidates() -> list[Path]:
    """Files that are archivable, over threshold, and not recently modified."""
    now = time.time()
    out = []
    if not DATA_DIR.is_dir():
        return out
    for entry in DATA_DIR.iterdir():
        if not entry.is_file():
            continue
        if not _is_archivable(entry.name):
            continue
        try:
            st = entry.stat()
        except OSError:
            continue
        if st.st_size < THRESHOLD_BYTES:
            continue
        if (now - st.st_mtime) < QUIESCENCE_SEC:
            log.info("skipping %s this cycle: modified too recently to be safe", entry.name)
            continue
        out.append(entry)
    return out


def _build_drive_service():
    if not FOLDER_ID or not SERVICE_ACCOUNT_JSON_B64:
        return None
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        log.error(
            "google-api-python-client / google-auth not installed — "
            "archiver cannot upload. Add them to backend/requirements.txt."
        )
        return None

    try:
        key_json = base64.b64decode(SERVICE_ACCOUNT_JSON_B64).decode("utf-8")
        info = json.loads(key_json)
    except Exception as exc:
        log.error("GDRIVE_SERVICE_ACCOUNT_JSON is not valid base64-encoded JSON: %s", exc)
        return None

    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/drive.file"]
    )
    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _upload_to_drive(service, archive_path: Path) -> str | None:
    from googleapiclient.http import MediaFileUpload

    metadata = {"name": archive_path.name, "parents": [FOLDER_ID]}
    media = MediaFileUpload(str(archive_path), mimetype="application/gzip", resumable=True)
    request = service.files().create(body=metadata, media_body=media, fields="id")

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            log.info("uploading %s: %d%%", archive_path.name, int(status.progress() * 100))
    return response.get("id") if response else None


def _archive_and_upload(service, files: list[Path]) -> int:
    """Tar+gzip the given files, upload, clear locals on success.
    Returns bytes successfully archived (0 if nothing was uploaded)."""
    if not files:
        return 0

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive_name = f"scanner-archive-{stamp}.tar.gz"
    archive_path = DATA_DIR / archive_name

    total_size = sum(f.stat().st_size for f in files)
    log.info("archiving %d file(s), %.1f MB total -> %s", len(files), total_size / 1024 / 1024, archive_name)

    try:
        with tarfile.open(archive_path, "w:gz") as tar:
            for f in files:
                tar.add(f, arcname=f.name)
    except Exception as exc:
        log.error("failed to build archive, leaving source files untouched: %s", exc)
        archive_path.unlink(missing_ok=True)
        return 0

    if service is None:
        log.error(
            "Google Drive is not configured (GDRIVE_FOLDER_ID / "
            "GDRIVE_SERVICE_ACCOUNT_JSON missing) — archive built locally "
            "but NOT uploaded, so source files are kept. Set those env "
            "vars to actually offload data."
        )
        return 0

    try:
        file_id = _upload_to_drive(service, archive_path)
    except Exception as exc:
        log.error("upload failed, leaving source files untouched and retrying next cycle: %s", exc)
        archive_path.unlink(missing_ok=True)
        return 0

    if not file_id:
        log.error("upload returned no file id — treating as failure, source files kept")
        archive_path.unlink(missing_ok=True)
        return 0

    log.info("upload confirmed (drive file id=%s) — clearing local sources", file_id)

    # Only now, with a confirmed successful upload, do we touch the originals.
    for f in files:
        try:
            # Truncate rather than delete: a process that still holds this
            # path open (e.g. python logging's FileHandler) keeps writing
            # from an empty file instead of writing to a now-missing inode.
            with open(f, "r+b") as fh:
                fh.truncate(0)
        except FileNotFoundError:
            pass
        except Exception as exc:
            log.warning("could not clear %s after successful upload: %s", f.name, exc)

    # The local archive itself was only staging; it's safely in Drive now.
    archive_path.unlink(missing_ok=True)

    return total_size


def run_forever() -> None:
    log.info(
        "drive_archiver starting: watching %s, threshold=%.0fMB, interval=%ds",
        DATA_DIR, THRESHOLD_BYTES / 1024 / 1024, CHECK_INTERVAL_SEC,
    )
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    stats = _load_stats()
    service = _build_drive_service()
    if service is None:
        log.warning(
            "Google Drive not configured yet — archiver will keep checking "
            "but will not delete anything until GDRIVE_FOLDER_ID and "
            "GDRIVE_SERVICE_ACCOUNT_JSON are set."
        )

    while True:
        try:
            if service is None:
                service = _build_drive_service()  # retry in case vars arrive later

            candidates = _quiescent_candidates()
            archived_bytes = _archive_and_upload(service, candidates)
            if archived_bytes:
                stats["total_bytes_archived"] = stats.get("total_bytes_archived", 0) + archived_bytes
                stats["archive_count"] = stats.get("archive_count", 0) + 1
                stats["last_archive_at"] = datetime.now(timezone.utc).isoformat()
                _save_stats(stats)
                log.info(
                    "cumulative archived so far: %.2f GB across %d archive(s)",
                    stats["total_bytes_archived"] / 1024 / 1024 / 1024,
                    stats["archive_count"],
                )
        except Exception:
            log.exception("unexpected error in archiver loop — will retry next cycle")

        time.sleep(CHECK_INTERVAL_SEC)


if __name__ == "__main__":
    run_forever()
