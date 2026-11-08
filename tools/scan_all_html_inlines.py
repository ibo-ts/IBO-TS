import glob
import re

for h in sorted(glob.glob('backend/static/*.html')):
    with open(h, 'r', encoding='utf-8') as f:
        text = f.read()
    styles = re.findall(r'style="([^"]+)"', text)
    hardcoded = []
    for s in styles:
        s_lower = s.lower()
        if 'background' in s_lower or 'color' in s_lower:
            # check for hardcoded light backgrounds or dark text #0f172a
            if any(c in s_lower for c in ['#ffffff', 'background:#fff', 'background: #fff', 'background:white', '#f8fafc', '#f1f5f9', '#0f172a']):
                if 'var(' not in s:
                    hardcoded.append(s.strip())
    if hardcoded:
        print(f"\n[{h}] -> {len(hardcoded)} items:")
        for x in hardcoded[:5]:
            print(f"   {x[:90]}")
print("\nDone scanning all HTML files.")
