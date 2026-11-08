import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "backend" / "static"

for html_file in sorted(STATIC_DIR.glob("*.html")):
    content = html_file.read_text(encoding="utf-8")
    styles = re.findall(r'<style[^>]*>(.*?)</style>', content, re.DOTALL)
    if not styles:
        continue
    
    # Check if there are light backgrounds in style block
    for s_idx, s in enumerate(styles):
        # find rules with #fff, white, #f8fafc, #f1f5f9
        matches = re.findall(r'([^{}]*?)\{([^{}]*?(?:background|background-color)\s*:\s*(?:#fff\b|#ffffff\b|white\b|#f8fafc\b|#f1f5f9\b)[^{}]*?)\}', s, re.IGNORECASE)
        unoverridden = []
        for sel, body in matches:
            sel = sel.strip()
            # check if sel has a dark theme counterpart in s or in CSS
            if "[data-theme" not in sel and ":root" not in sel:
                unoverridden.append((sel, body.strip()))
        if unoverridden:
            print(f"\n[{html_file.name} - style block {s_idx+1}] ({len(unoverridden)} rules):")
            for sel, b in unoverridden[:8]:
                print(f"  {sel} -> {b}")
            if len(unoverridden) > 8:
                print(f"  ... and {len(unoverridden) - 8} more")
