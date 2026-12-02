"""Archive every 100 trade screenshots to Google Drive and purge local files."""
from __future__ import annotations

import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "data" / "trade_screenshots"
ARCHIVE_OUTBOX = Path(__file__).resolve().parents[1] / "data" / "gdrive_archive_outbox"


def archive_if_needed(batch_size: int = 100) -> Dict[str, Any]:
    """When local screenshots reach `batch_size`, zip them for Google Drive and delete originals."""
    if not SCREENSHOT_DIR.exists():
        return {"archived": False, "count": 0}

    files: List[Path] = sorted(
        [p for p in SCREENSHOT_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".webp"}]
    )
    if len(files) < batch_size:
        return {"archived": False, "count": len(files)}

    batch = files[:batch_size]
    ARCHIVE_OUTBOX.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    zip_path = ARCHIVE_OUTBOX / f"ibo_ts_screenshots_{ts}_{len(batch)}.zip"

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in batch:
            zf.write(f, arcname=f.name)

    for f in batch:
        f.unlink(missing_ok=True)

    return {
        "archived": True,
        "count": len(batch),
        "archive_zip": str(zip_path),
        "deleted_from_backend": len(batch),
    }

