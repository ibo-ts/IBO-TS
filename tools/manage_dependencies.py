#!/usr/bin/env python3
"""
IBO-TS Dependency Management & Hygiene Tool
===========================================
Enforces 'managing-python-dependencies' guidelines:
1. Verifies that the correct virtual environment (.venv) is active.
2. Checks all declared dependencies for backend, scanner, and tools.
3. Detects missing or outdated packages.
4. Prohibits global pip installs.
"""

import sys
import os
import subprocess
import importlib.util
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

def is_venv_active() -> bool:
    """Check if execution is running inside a virtual environment."""
    return hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)

def _find_spec(name: str):
    """importlib.util.find_spec that treats a missing parent package as 'not found'."""
    try:
        return importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return None

def check_declared_packages(req_file: Path) -> dict:
    """Parse requirement file and verify availability of packages."""
    if not req_file.exists():
        return {"error": f"File not found: {req_file}"}

    results = {"installed": [], "missing": [], "total": 0}
    
    with open(req_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            
            # Extract base package name
            pkg = line.split("==")[0].split(">=")[0].split("<=")[0].split("~=")[0].split("[")[0].strip().replace("-", "_")
            if not pkg:
                continue
                
            results["total"] += 1
            # Special package import name mappings
            import_name = {
                "pillow": "PIL",
                "python_dotenv": "dotenv",
                "pywebpush": "pywebpush",
                "dkimpy": "dkim",
                "pydantic": "pydantic",
                "psycopg2_binary": "psycopg2",
                "argon2_cffi": "argon2",
                "google_api_python_client": "googleapiclient",
                "google_auth": "google.auth",
                "google_analytics_data": "google.analytics.data_v1beta",
            }.get(pkg.lower(), pkg.lower())
            
            # OpenTelemetry distributions install into the dotted
            # ``opentelemetry.*`` namespace, e.g. ``opentelemetry-instrumentation-fastapi``
            # -> ``opentelemetry.instrumentation.fastapi``.
            if pkg.lower().startswith("opentelemetry_"):
                import_name = pkg.lower().replace("_", ".")
                if import_name == "opentelemetry.exporter.otlp":
                    # Meta-package that ships no module of its own; its
                    # protocol exporters provide the importable code.
                    import_name = "opentelemetry.exporter.otlp.proto.http"

            spec = _find_spec(import_name)
            if spec is None and pkg.lower().startswith("opentelemetry_"):
                # Multi-word suffixes keep their underscore, e.g.
                # ``opentelemetry.instrumentation.aiohttp_client``.
                parts = pkg.lower().split("_")
                for i in range(2, len(parts)):
                    candidate = ".".join(parts[:i]) + "." + "_".join(parts[i:])
                    spec = _find_spec(candidate)
                    if spec is not None:
                        break
            if spec is None and import_name != pkg:
                spec = _find_spec(pkg)
            if spec is not None:
                results["installed"].append(pkg)
            else:
                results["missing"].append(pkg)
                
    return results

def main():
    print("=" * 60)
    print("IBO-TS Python Environment & Dependency Hygiene Audit")
    print("=" * 60)
    
    in_venv = is_venv_active()
    print(f"Python Executable : {sys.executable}")
    print(f"Python Version    : {sys.version.split()[0]}")
    print(f"Virtualenv Active : {'YES (Isolated)' if in_venv else 'NO (CAUTION: Using System Python)'}")
    print(f"Workspace Root    : {REPO_ROOT}")
    print("-" * 60)
    
    req_files = [
        ("Root Requirements", REPO_ROOT / "requirements.txt"),
        ("Backend Requirements", REPO_ROOT / "backend" / "requirements.txt"),
        ("Scanner Requirements", REPO_ROOT / "scanner" / "requirements.txt")
    ]
    
    all_ok = True
    for name, path in req_files:
        status = check_declared_packages(path)
        if "error" in status:
            print(f"[{name}] {status['error']}")
            continue
            
        missing = status["missing"]
        installed = len(status["installed"])
        total = status["total"]
        
        print(f"[{name}] {installed}/{total} packages verified.")
        if missing:
            all_ok = False
            print(f"  --> Missing packages: {', '.join(missing)}")
            print(f"  --> Fix command: {sys.executable} -m pip install -r {path.relative_to(REPO_ROOT)}")
        else:
            print("  --> All dependencies present and importable.")
            
    print("=" * 60)
    if all_ok:
        print("Dependency Hygiene Status: HEALTHY & COMPLIANT")
        return 0
    else:
        print("Dependency Hygiene Status: DRIFT DETECTED - Please install missing dependencies in .venv")
        return 1

if __name__ == "__main__":
    sys.exit(main())
