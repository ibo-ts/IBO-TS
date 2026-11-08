import glob
import re

for j in sorted(glob.glob('backend/static/js/*.js')):
    with open(j, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    hardcoded = []
    for idx, line in enumerate(lines, 1):
        line_clean = line.strip()
        # look for style.background, style.backgroundColor, or HTML strings with background:
        if re.search(r'style\.(background|color)\s*=', line_clean) or re.search(r'background(-color)?\s*:\s*(#fff|white|#f8fafc|#f1f5f9)', line_clean, re.I):
            if 'var(' not in line_clean and not line_clean.startswith('//') and not line_clean.startswith('*'):
                hardcoded.append((idx, line_clean))
    if hardcoded:
        print(f"\n[{j}] -> {len(hardcoded)} items:")
        for idx, x in hardcoded:
            print(f"   L{idx}: {x[:100]}")
print("\nDone scanning all JS files.")
