with open('backend/static/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(650, 750):
    if i < len(lines):
        print(f'{i+1}: {lines[i].strip()}')

