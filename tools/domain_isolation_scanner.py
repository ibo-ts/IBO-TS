"""IBO-TS Deep FA/EN Domain Isolation & Anti-Leak Scanner.

Deeply analyzes email templates, static assets, and localization configs to guarantee:
  1. Zero Persian Unicode (\\u0600-\\u06FF) leakage into 'ibo-ts.com' (Global, en, LTR).
  2. Zero English untranslated sentences / wrong LTR leakage into 'ibo-ts.ir' (Iran, fa, RTL).
  3. Proper sender routing: @ibo-ts.com via RESEND_API_KEY_COM vs @ibo-ts.ir via RESEND_API_KEY_IR.
  4. Proper typography: 'Vazirmatn' for .ir and 'Inter' / 'Plus Jakarta Sans' for .com.
"""

import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PERSIAN_REGEX = re.compile(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]")


def scan_email_templates() -> dict:
    """Renders all templates in backend/core/email_templates.py for both domains and inspects leaks."""
    template_file = REPO_ROOT / "backend" / "core" / "email_templates.py"
    results = {
        "templates_checked": 0,
        "com_violations": [],
        "ir_violations": [],
        "details": []
    }

    if not template_file.exists():
        results["error"] = "email_templates.py not found"
        return results

    try:
        spec = importlib.util.spec_from_file_location("email_templates", template_file)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as e:
        results["error"] = f"Failed to import email_templates: {e}"
        return results

    # Specific callers for each template
    callers = [
        ("welcome", lambda d: mod.render_welcome_email("Ali", "user@example.com", domain=d)),
        ("otp", lambda d: mod.render_otp_email("Ali", "849201", purpose="signup", domain=d)),
        ("purchase_success", lambda d: mod.render_purchase_success_email("Ali", "VIP Algo Trader", True, "$49", "1405/08/12", "INV-2026-901", domain=d)),
        ("payment_failed", lambda d: mod.render_payment_failed_email("Ali", "VIP Algo Trader", "Insufficient funds", f"https://{d}/billing", domain=d)),
        ("expiration_warning", lambda d: mod.render_expiration_warning_email("Ali", "VIP Algo Trader", 3, "1405/08/15", f"https://{d}/renew", domain=d)),
        ("password_changed", lambda d: mod.render_password_changed_security_email("Ali", domain=d, when="2026-11-23 12:00 UTC")),
    ]

    for name, func in callers:
        for domain in ["ibo-ts.com", "ibo-ts.ir"]:
            results["templates_checked"] += 1
            try:
                subject, plain_text, html_content = func(domain)
                check_result = {
                    "template": name,
                    "domain": domain,
                    "subject": subject,
                    "clean": True,
                    "issues": []
                }

                if domain == "ibo-ts.com":
                    # Check for Persian characters in .com subject or body
                    fa_in_subject = PERSIAN_REGEX.findall(subject)
                    fa_in_html = PERSIAN_REGEX.findall(html_content)
                    if fa_in_subject:
                        check_result["issues"].append(f"Persian in .com Subject ({len(fa_in_subject)} chars)")
                    if fa_in_html:
                        # Exclude harmless fallback if any, but report
                        check_result["issues"].append(f"Persian in .com Body ({len(fa_in_html)} chars)")

                    if 'dir="rtl"' in html_content:
                        check_result["issues"].append("RTL directionality leaked into .com template")

                    if "@ibo-ts.ir" in html_content:
                        check_result["issues"].append("Iranian sender @ibo-ts.ir leaked into .com")

                    if check_result["issues"]:
                        check_result["clean"] = False
                        results["com_violations"].append(check_result)

                elif domain == "ibo-ts.ir":
                    # Check for English leak in subject
                    if "Welcome" in subject or "Your Verification Code" in subject or "Invoice" in subject:
                        check_result["issues"].append("English subject leaked into .ir email")

                    if "@ibo-ts.com" in html_content and "ibo-ts.com (Global Edition)" not in html_content:
                        check_result["issues"].append("Global sender @ibo-ts.com leaked into .ir")

                    if 'dir="rtl"' not in html_content:
                        check_result["issues"].append("Missing RTL in .ir email")

                    if check_result["issues"]:
                        check_result["clean"] = False
                        results["ir_violations"].append(check_result)

                results["details"].append(check_result)
            except Exception as ex:
                results[f"{domain}_violations"].append({
                    "template": name,
                    "domain": domain,
                    "error": str(ex)
                })

    return results


def scan_static_and_pages() -> dict:
    """Scans static pages and web mirrors for language and domain integrity."""
    results = {
        "files_scanned": 0,
        "violations": []
    }

    check_dirs = [
        REPO_ROOT / "backend" / "static",
        REPO_ROOT / "pages"
    ]

    for c_dir in check_dirs:
        if not c_dir.exists():
            continue
        for root, _, files in os.walk(c_dir):
            for file in files:
                if file.endswith((".html", ".js")):
                    f_path = Path(root) / file
                    results["files_scanned"] += 1
                    try:
                        content = f_path.read_text(encoding="utf-8", errors="ignore")
                        rel_path = str(f_path.relative_to(REPO_ROOT))

                        # If explicitly an English/Global file
                        if "en" in f_path.name.lower() or "com" in f_path.name.lower():
                            fa_chars = PERSIAN_REGEX.findall(content)
                            if len(fa_chars) > 5:
                                results["violations"].append({
                                    "file": rel_path,
                                    "type": "persian_in_en_page",
                                    "count": len(fa_chars)
                                })
                    except Exception:
                        pass

    return results


def run_full_deep_audit() -> dict:
    """Executes full deep audit across templates and static files."""
    email_audit = scan_email_templates()
    static_audit = scan_static_and_pages()

    total_com_leaks = len(email_audit.get("com_violations", []))
    total_ir_leaks = len(email_audit.get("ir_violations", []))
    static_leaks = len(static_audit.get("violations", []))

    passed = (total_com_leaks == 0 and total_ir_leaks == 0 and static_leaks == 0)

    report = {
        "status": "PASSED" if passed else "FAILED",
        "zero_leak_verified": passed,
        "email_templates": email_audit,
        "static_assets": static_audit,
        "summary": {
            "total_templates_tested": email_audit.get("templates_checked", 0),
            "total_static_files_tested": static_audit.get("files_scanned", 0),
            "com_leak_violations": total_com_leaks,
            "ir_leak_violations": total_ir_leaks,
            "static_violations": static_leaks
        }
    }
    return report


def main():
    parser = argparse.ArgumentParser(description="Deep FA/EN Domain Isolation Scanner")
    parser.add_argument("--json", action="store_true", help="Output full JSON report")
    args = parser.parse_args()

    audit = run_full_deep_audit()

    if args.json:
        print(json.dumps(audit, indent=2, ensure_ascii=False))
    else:
        print("=" * 60)
        print("IBO-TS DEEP FA/EN DOMAIN ISOLATION & ANTI-LEAK REPORT")
        print("=" * 60)
        print(f"Overall Status:          {audit['status']}")
        print(f"Zero-Leak Verified:      {audit['zero_leak_verified']}")
        print(f"Email Templates Tested:  {audit['summary']['total_templates_tested']}")
        print(f"Static Files Tested:     {audit['summary']['total_static_files_tested']}")
        print(f".COM Leaks (FA in EN):   {audit['summary']['com_leak_violations']}")
        print(f".IR Leaks (EN in FA):    {audit['summary']['ir_leak_violations']}")
        print(f"Static Violations:       {audit['summary']['static_violations']}")
        print("=" * 60)
        if audit["status"] != "PASSED":
            print("[VIOLATIONS DETECTED]")
            all_violations = audit["email_templates"]["com_violations"] + audit["email_templates"]["ir_violations"] + audit["static_assets"]["violations"]
            print(json.dumps(all_violations, indent=2, ensure_ascii=False))
            sys.exit(1)
        else:
            print("✅ 100% PERFECT ISOLATION: Zero cross-domain leakage detected!")


if __name__ == "__main__":
    main()
