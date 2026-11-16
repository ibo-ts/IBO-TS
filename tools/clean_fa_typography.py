import glob
import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

fa_dirs = [repo_root / "backend" / "static", repo_root / "pages"]
fa_files = []
for d in fa_dirs:
    for p in d.rglob("*.html"):
        if "en" not in p.parts:
            fa_files.append(p)

print(f"Polishing typography in {len(fa_files)} Persian HTML files...")

# Fix spacing before punctuation: word + space + punct -> word + punct + space
punct_cleaner = re.compile(r'([\u0600-\u06FF]+)\s+([،؛.؟!:])')

fixed = 0
for p in fa_files:
    content = p.read_text(encoding="utf-8", errors="ignore")
    orig = content
    # Replace space before punctuation outside of tags
    parts = re.split(r'(<[^>]+>)', content)
    in_script = False
    in_style = False
    for i, part in enumerate(parts):
        if not part:
            continue
        if part.startswith('<'):
            pl = part.lower()
            if pl.startswith('<script'):
                in_script = True
            elif pl.startswith('</script'):
                in_script = False
            elif pl.startswith('<style'):
                in_style = True
            elif pl.startswith('</style'):
                in_style = False
            continue
        if not in_script and not in_style:
            # Clean punctuation spacing
            part = punct_cleaner.sub(r'\1\2', part)
            parts[i] = part
            
    new_content = "".join(parts)
    if new_content != orig:
        p.write_text(new_content, encoding="utf-8")
        fixed += 1

print(f"Successfully cleaned typography spacing in {fixed} Persian HTML files.")

