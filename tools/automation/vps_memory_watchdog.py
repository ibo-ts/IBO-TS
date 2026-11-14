#!/usr/bin/env python3
"""
VPS Process Memory & Leak Watchdog
==================================
Monitors memory consumption (RSS, VMS) for all IBO-TS production services:
- Backend (FastAPI uvicorn)
- Scanner (Flask continuous wheel)
- Cloudflared tunnel
- Nginx reverse proxy

Logs metrics into logs/memory_watchdog.json and detects runaway memory leaks.
"""

import datetime
import json
import os
import sys
from pathlib import Path

try:
    import psutil
except ImportError:
    psutil = None

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
LOGS_DIR = REPO_ROOT / "logs"
MEMORY_LOG_PATH = LOGS_DIR / "memory_watchdog.json"
MAX_PROCESS_MB = 1024  # 1 GB threshold alert


def audit_system_memory() -> dict:
    if not psutil:
        return {"error": "psutil not installed"}

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "system_ram": {
            "total_mb": round(psutil.virtual_memory().total / (1024 * 1024), 2),
            "available_mb": round(psutil.virtual_memory().available / (1024 * 1024), 2),
            "percent_used": psutil.virtual_memory().percent,
        },
        "services": {},
        "warnings": [],
    }

    target_keywords = ["python", "nginx", "cloudflared"]

    for proc in psutil.process_iter(["pid", "name", "cmdline", "memory_info"]):
        try:
            p_name = proc.info["name"] or ""
            p_cmd = " ".join(proc.info["cmdline"] or [])
            
            is_target = any(k in p_name.lower() for k in target_keywords)
            if not is_target:
                continue

            # Identify service type
            service_tag = None
            if "backend" in p_cmd or "uvicorn" in p_cmd or "api.app" in p_cmd:
                service_tag = "ibots-backend"
            elif "scanner" in p_cmd or "smart_server" in p_cmd:
                service_tag = "ibots-scanner"
            elif "cloudflared" in p_name.lower():
                service_tag = "ibots-cloudflared"
            elif "nginx" in p_name.lower():
                service_tag = "ibots-nginx"

            if service_tag:
                mem = proc.info["memory_info"]
                rss_mb = round(mem.rss / (1024 * 1024), 2)
                vms_mb = round(mem.vms / (1024 * 1024), 2)

                report["services"][service_tag] = {
                    "pid": proc.info["pid"],
                    "rss_mb": rss_mb,
                    "vms_mb": vms_mb,
                }

                if rss_mb > MAX_PROCESS_MB:
                    report["warnings"].append(
                        f"HIGH MEMORY: {service_tag} (PID {proc.info['pid']}) using {rss_mb} MB > {MAX_PROCESS_MB} MB"
                    )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    with open(MEMORY_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    rep = audit_system_memory()
    print(json.dumps(rep, indent=2))
