import os
import re

pattern = re.compile(r"""(?:["'>]|^)\s*([0-9\u06F0-\u06F9]{1,2}\.\s+[^\r\n"'>]{3,})""")
results = []

for root, dirs, files in os.walk('frontend/src'):
    for f in files:
        if f.endswith(('.tsx', '.ts')):
            path = os.path.join(root, f)
            with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
                lines = fp.readlines()
            for line_no, line in enumerate(lines, 1):
                clean = line.strip()
                if clean.startswith('//') or clean.startswith('*'):
                    continue
                m = pattern.search(line)
                if m:
                    txt = m.group(1).strip()
                    if re.match(r'^\d+\.\d+', txt):
                        continue
                    if 'version' in txt.lower():
                        continue
                    results.append((path, line_no, txt))

print(f"Total found (including Persian digits): {len(results)}")
for p, l, t in results:
    print(f"{p}:{l} -> {t}")
