import os
import glob
import re

css_text = ""
for c in ["backend/static/css/template.css", "backend/static/css/style.css"]:
    with open(c, "r", encoding="utf-8") as f:
        css_text += "\n" + f.read()

# Check dark mode coverage for common element types
elements_to_check = [
    "input", "select", "textarea", "table", "th", "td", "tr",
    ".btn-secondary", ".btn-outline", ".card", ".modal", ".modal-content",
    ".modal-container-box", ".dropdown", ".dropdown-menu", ".nav-link",
    ".badge", ".pill", ".tab", ".st-expired", ".pum-method", ".pum-net",
    "#iboBuyModal", "#authModal", "#dailyReportModal"
]

print("=== CHECKING CSS DARK MODE RULES COVERAGE ===")
for elem in elements_to_check:
    # Look for [data-theme="dark"] ... elem
    matches = re.findall(rf'\[data-theme=["\']?dark["\']?\][^{{]*{re.escape(elem)}', css_text, re.IGNORECASE)
    print(f"{elem:22} -> {len(matches)} dark rules found")

# Now let's inspect all unique class names across HTML files
html_classes = set()
for h in glob.glob("backend/static/*.html"):
    with open(h, "r", encoding="utf-8") as f:
        content = f.read()
    classes = re.findall(r'class=["\']([^"\']+)["\']', content)
    for cl in classes:
        for c in cl.split():
            html_classes.add(c)

print(f"\nTotal unique classes across HTML files: {len(html_classes)}")

# Check which classes have background or border or color defined in style.css or template.css
# and whether they have dark mode overrides
print("\n=== CHECKING LIGHT STYLES IN CSS WITHOUT DARK OVERRIDE ===")
rules = re.findall(r'([^{}]+)\{([^{}]+)\}', css_text)

light_bg_selectors = []
for sel, body in rules:
    sel_clean = sel.strip()
    if 'data-theme' in sel_clean or '@media' in sel_clean or '@keyframes' in sel_clean:
        continue
    # check if body has light background
    if re.search(r'background(-color)?\s*:\s*(#fff\b|#ffffff\b|white\b|#f8fafc\b|#f1f5f9\b|#f3f4f6\b|rgba\(255,\s*255,\s*255,\s*1\))', body, re.IGNORECASE):
        # check if it uses var(
        if 'var(' not in body:
            light_bg_selectors.append((sel_clean, body.strip()))

print(f"Found {len(light_bg_selectors)} rules with hardcoded light backgrounds without var():")
for sel, b in light_bg_selectors:
    # check if this selector has a dark theme counterpart
    first_part = sel.split(',')[0].strip().split(':')[0].strip()
    has_dark = re.search(rf'\[data-theme=["\']?dark["\']?\].*{re.escape(first_part)}', css_text, re.IGNORECASE)
    status = "COVERED IN DARK" if has_dark else "⚠️ POTENTIALLY UNCOVERED"
    print(f"[{status}] {sel[:60]}")
