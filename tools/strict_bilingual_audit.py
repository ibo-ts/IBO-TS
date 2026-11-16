import glob
import re
import os
import sys
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

fa_char_regex = re.compile(r'[\u0600-\u06FF]')
en_dirs = [
    repo_root / "backend" / "static" / "en",
    repo_root / "pages" / "en",
    repo_root / "pages" / "static" / "en"
]

fa_dirs = [
    repo_root / "backend" / "static",
    repo_root / "pages",
    repo_root / "pages" / "static"
]

report = {
    "en_leaks": [],
    "fa_typography_issues": [],
    "alignment_issues": [],
    "title_meta_issues": []
}

# 1. Audit all English pages for ANY Persian characters
print("=== 1. AUDITING ALL ENGLISH FILES (.COM) ===")
for ed in en_dirs:
    if not ed.exists():
        continue
    for p in ed.rglob("*.html"):
        content = p.read_text(encoding="utf-8", errors="ignore")
        # Check title and meta
        title_match = re.search(r'<title>(.*?)</title>', content, re.DOTALL | re.IGNORECASE)
        if title_match and fa_char_regex.search(title_match.group(1)):
            report["title_meta_issues"].append(f"{p}: Persian in <title>: {title_match.group(1).strip()}")

        # Check html dir and lang
        html_tag = re.search(r'<html[^>]*>', content, re.IGNORECASE)
        if html_tag:
            tag_str = html_tag.group(0).lower()
            if 'dir="rtl"' in tag_str or "dir='rtl'" in tag_str:
                report["alignment_issues"].append(f"{p}: English page has dir='rtl'")
            if 'lang="fa"' in tag_str or "lang='fa'" in tag_str:
                report["alignment_issues"].append(f"{p}: English page has lang='fa'")

        # Strip scripts and styles for content check, BUT also inspect JS string literals in scripts for Persian UI text!
        # First check DOM
        c_no_code = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', content, flags=re.DOTALL | re.IGNORECASE)
        dom_fa = fa_char_regex.findall(c_no_code)
        if dom_fa:
            examples = re.findall(r'([^<>\n]{0,30}[\u0600-\u06FF]+[^<>\n]{0,30})', c_no_code)[:5]
            report["en_leaks"].append(f"[DOM LEAK] {p.relative_to(repo_root)}: {len(dom_fa)} Persian chars! Examples: {examples}")

        # Check JS scripts for Persian strings injected into DOM (innerHTML, textContent, etc.)
        for s_match in re.finditer(r'<script[^>]*>(.*?)</script>', content, flags=re.DOTALL | re.IGNORECASE):
            script_body = s_match.group(1)
            # Find Persian strings
            js_fa = re.findall(r'([\'"][^\'"\n]{0,40}[\u0600-\u06FF]+[^\'"\n]{0,40}[\'"])', script_body)
            if js_fa:
                report["en_leaks"].append(f"[JS SCRIPT LEAK] {p.relative_to(repo_root)}: {len(js_fa)} Persian string literals in script! Examples: {js_fa[:5]}")

# 2. Audit all Persian pages (.IR) for typography and formatting
print("=== 2. AUDITING ALL PERSIAN FILES (.IR) ===")
bad_punct_regex = re.compile(r'([\u0600-\u06FF]+)\s+([،؛.؟!:])')
persian_digits_regex = re.compile(r'[۰-۹]')

for fd in fa_dirs:
    if not fd.exists():
        continue
    for p in fd.rglob("*.html"):
        if "en" in p.parts:
            continue
        content = p.read_text(encoding="utf-8", errors="ignore")
        # Check html dir
        html_tag = re.search(r'<html[^>]*>', content, re.IGNORECASE)
        if html_tag:
            tag_str = html_tag.group(0).lower()
            if 'dir="ltr"' in tag_str or "dir='ltr'" in tag_str:
                report["alignment_issues"].append(f"{p}: Persian page has dir='ltr'")

        c_no_code = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', content, flags=re.DOTALL | re.IGNORECASE)
        bad_punct = bad_punct_regex.findall(c_no_code)
        if bad_punct:
            report["fa_typography_issues"].append(f"{p.relative_to(repo_root)}: {len(bad_punct)} punctuation spaces: {bad_punct[:3]}")

        # Persian digits check (in financial metrics or general DOM)
        p_digits = persian_digits_regex.findall(c_no_code)
        if p_digits:
            report["fa_typography_issues"].append(f"{p.relative_to(repo_root)}: {len(p_digits)} Persian digits found: {p_digits[:5]}")

print("\n" + "="*80)
print(f"AUDIT SUMMARY:")
print(f" - English leaks found: {len(report['en_leaks'])}")
print(f" - Persian typography issues: {len(report['fa_typography_issues'])}")
print(f" - Alignment / Dir issues: {len(report['alignment_issues'])}")
print(f" - Title / Meta issues: {len(report['title_meta_issues'])}")
print("="*80)

for k, issues in report.items():
    if issues:
        print(f"\n[{k.upper()}] ({len(issues)} issues):")
        for iss in issues:
            print("  *", iss)
