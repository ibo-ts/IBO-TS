import os
import re
import glob

dirs_to_check = [
    ("backend/static", False),
    ("backend/static/en", True),
    ("pages", False),
    ("pages/en", True),
    ("pages/static", False),
    ("pages/static/en", True)
]

# Patterns:
# Persian file with English in parentheses: e.g. معامله (Trade) or (Spot) or (Futures)
# English file with Persian in parentheses: e.g. Trade (معامله)

fa_char = r'[\u0600-\u06FF]'
en_char = r'[a-zA-Z]'

# Pattern 1: Any Persian text followed by (English...) or (English...) followed by Persian
p_fa_with_en_paren = re.compile(rf'({fa_char}+[^\(\)\n\r<]{{0,50}})\(\s*({en_char}+[^\(\)\n\r<]{{0,30}})\s*\)', re.UNICODE)
p_en_paren_with_fa = re.compile(rf'\(\s*({en_char}+[^\(\)\n\r<]{{0,30}})\s*\)\s*({fa_char}+)', re.UNICODE)

# Pattern 2: For English files: any Persian character at all!
p_any_fa = re.compile(rf'{fa_char}', re.UNICODE)

# Pattern 3: English text followed by (Persian...)
p_en_with_fa_paren = re.compile(rf'({en_char}+[^\(\)\n\r<]{{0,50}})\(\s*({fa_char}+[^\(\)\n\r<]{{0,30}})\s*\)', re.UNICODE)

print("=== AUDIT START ===")

for dir_path, is_en in dirs_to_check:
    if not os.path.exists(dir_path):
        continue
    for fname in os.listdir(dir_path):
        if not fname.endswith('.html'):
            continue
        fpath = os.path.join(dir_path, fname)
        with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        # Remove <script> and <style> tags to only check visible HTML/text
        clean_content = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', content, flags=re.DOTALL | re.IGNORECASE)

        if not is_en:
            # Check Persian file for (English)
            matches1 = p_fa_with_en_paren.findall(clean_content)
            matches2 = p_en_paren_with_fa.findall(clean_content)
            if matches1 or matches2:
                print(f"[FA PAGE WITH EN PAREN] {fpath}:")
                for m in matches1[:10]:
                    print(f"   match: '{m[0]}' + '({m[1]})'")
                for m in matches2[:10]:
                    print(f"   match2: '({m[0]})' + '{m[1]}'")
        else:
            # Check English file for any Persian
            fa_matches = p_any_fa.findall(clean_content)
            if fa_matches:
                print(f"[EN PAGE WITH FA CHARACTERS] {fpath}: count={len(fa_matches)}")
                # Show snippets
                for m in re.finditer(rf'(.{{0,30}}{fa_char}+.{{0,30}})', clean_content):
                    print(f"   snippet: {m.group(0).strip()}")
                    break

print("=== AUDIT FINISHED ===")

