# -*- coding: utf-8 -*-
"""Urban VPN Controller for IBO-TS Management & Operations.

Empowers the Manager (Orchestrator) and DevOps/SRE agents to inspect,
launch, and control the Urban VPN desktop client and service on this Windows VPS.
Provides automated status reporting, IP geolocation verification, and country
priority handling (1st: Germany [DE], 2nd: United Kingdom [UK/GB]).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

URBAN_APP_PATH = Path(r"C:\Program Files\UrbanVPN\bin\urban-vpn-app.exe")
URBAN_SERVICE_NAME = "UrbanVPN-Service"

COUNTRY_PRIORITIES = [
    {"code": "DE", "name": "Germany", "priority": 1},
    {"code": "GB", "name": "United Kingdom", "priority": 2},
    {"code": "NL", "name": "Netherlands", "priority": 3},
    {"code": "FR", "name": "France", "priority": 4},
]


def get_public_ip_info() -> Dict[str, Any]:
    """Retrieves current outbound public IP and geolocation."""
    try:
        import httpx
        with httpx.Client(timeout=6.0) as client:
            resp = client.get("https://ipinfo.io/json")
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "ip": data.get("ip", "Unknown"),
                    "country": data.get("country", "Unknown"),
                    "city": data.get("city", "Unknown"),
                    "region": data.get("region", "Unknown"),
                    "org": data.get("org", "Unknown"),
                    "timezone": data.get("timezone", "Unknown"),
                    "success": True,
                }
    except Exception as exc:
        pass

    # Fallback to api.ipify.org
    try:
        import httpx
        with httpx.Client(timeout=4.0) as client:
            resp = client.get("https://api.ipify.org?format=json")
            if resp.status_code == 200:
                return {"ip": resp.json().get("ip", "Unknown"), "country": "Unknown", "success": True}
    except Exception:
        pass

    return {"ip": "Offline / Unreachable", "country": "Unknown", "success": False}


def is_service_running() -> bool:
    """Checks whether UrbanVPN-Service is running."""
    try:
        out = subprocess.check_output(f'sc query "{URBAN_SERVICE_NAME}"', shell=True).decode(errors="ignore")
        return "RUNNING" in out
    except Exception:
        return False


def get_app_processes() -> list[int]:
    """Finds all running PIDs for urban-vpn-app."""
    try:
        out = subprocess.check_output('tasklist /FI "IMAGENAME eq urban-vpn-app.exe"', shell=True).decode(errors="ignore")
        pids = [int(p) for p in re.findall(r'urban-vpn-app\.exe\s+(\d+)', out, re.IGNORECASE)]
        return pids
    except Exception:
        return []


def open_urban_vpn(force_fresh: bool = False) -> Dict[str, Any]:
    """Launches or brings up the Urban VPN application on the VPS desktop."""
    if not URBAN_APP_PATH.exists():
        return {
            "success": False,
            "error": f"Urban VPN binary not found at {URBAN_APP_PATH}",
        }

    # 1. Ensure Windows service is active
    if not is_service_running():
        try:
            subprocess.run(f'sc start "{URBAN_SERVICE_NAME}"', shell=True, check=False)
            time.sleep(2)
        except Exception:
            pass

    # 2. If force_fresh, kill existing UI process to ensure clean window spawn
    pids = get_app_processes()
    if force_fresh and pids:
        for pid in pids:
            try:
                subprocess.run(f"taskkill /PID {pid} /F", shell=True, check=False)
            except Exception:
                pass
        time.sleep(1)

    # 3. Launch the desktop app
    try:
        subprocess.Popen([str(URBAN_APP_PATH)], shell=True)
        time.sleep(2)
        new_pids = get_app_processes()
        ip_info = get_public_ip_info()
        return {
            "success": True,
            "status": "opened",
            "service_running": is_service_running(),
            "pids": new_pids,
            "public_ip": ip_info,
            "priority_recommendation": COUNTRY_PRIORITIES[:2],
        }
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def get_full_urban_status() -> Dict[str, Any]:
    """Compiles complete health and network status for the Manager."""
    svc_running = is_service_running()
    pids = get_app_processes()
    ip_info = get_public_ip_info()

    current_country = ip_info.get("country", "")
    is_primary_germany = current_country == "DE"
    is_secondary_uk = current_country in ("GB", "UK")

    status_verdict = "Optimal" if (is_primary_germany or is_secondary_uk) else "Alternative / Unmatched"

    return {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "service_name": URBAN_SERVICE_NAME,
        "service_status": "RUNNING" if svc_running else "STOPPED",
        "app_processes": pids,
        "app_installed": URBAN_APP_PATH.exists(),
        "outbound_ip": ip_info.get("ip"),
        "country": current_country,
        "city": ip_info.get("city"),
        "org": ip_info.get("org"),
        "location_status": status_verdict,
        "country_priorities": COUNTRY_PRIORITIES,
        "recommendation": (
            "Germany (1st) Active"
            if is_primary_germany
            else ("UK (2nd) Active" if is_secondary_uk else "Recommended to route via Germany (1st) or UK (2nd)")
        ),
    }


def format_status_report() -> str:
    """Formats human-readable report for Telegram or terminal."""
    st = get_full_urban_status()
    lines = [
        "🌐 <b>[گزارش وضعیت سرویس Urban VPN و آی‌پی سرور VPS]</b>",
        "━━━━━━━━━━━━━━━━━━━━━━",
        f"⚡ <b>وضعیت سرویس ویندوز:</b> <code>{st['service_status']}</code>",
        f"💻 <b>پردازه‌های فعال برنامه:</b> <code>{st['app_processes']}</code>",
        f"📍 <b>آی‌پی خروجی سرور:</b> <code>{st['outbound_ip']}</code>",
        f"🌍 <b>موقعیت جغرافیایی:</b> <code>{st['country']} - {st['city']}</code> ({st['org']})",
        f"🎯 <b>انطباق با اولویت‌های مدیر:</b> <b>{st['recommendation']}</b>",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "📋 <b>ترتیب اولویت‌های تعیین‌شده توسط مالک پروژه:</b>",
        "  1️⃣ <b>اولویت اول:</b> آلمان (Germany - DE) 🇩🇪",
        "  2️⃣ <b>اولویت دوم:</b> انگلستان (United Kingdom - GB) 🇬🇧",
        "  3️⃣ <b>سایر لوکیشن‌ها:</b> هلند (NL) و فرانسه (FR)",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    action = sys.argv[1].lower() if len(sys.argv) > 1 else "status"

    if action == "open":
        res = open_urban_vpn(force_fresh="--fresh" in sys.argv)
        print(json.dumps(res, indent=2))
    elif action == "status":
        print(format_status_report())
    elif action == "json":
        print(json.dumps(get_full_urban_status(), indent=2))
    else:
        print(f"Usage: python tools/urban_vpn_controller.py [status|open|json]")

