import re

with open("backend/static/index.html", "r", encoding="utf-8") as f:
    lines = f.readlines()

dash_lines = []
in_dash = False
for i, line in enumerate(lines, 1):
    if 'id="dashboardSection"' in line:
        in_dash = True
    if in_dash:
        dash_lines.append((i, line))
        if '</section>' in line:
            break

found = 0
for idx, line in dash_lines:
    if re.search(r'[\u0600-\u06FF].*[()]+|[()] *[\u0600-\u06FF]', line):
        print(f"Parenthesis on line {idx}: {line.strip()}")
        found += 1

print(f"Total Persian parentheses found in dashboardSection: {found}")

