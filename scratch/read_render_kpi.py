with open('backend/static/js/app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(5400, 5460):
    if i < len(lines):
        print(f'{i+1}: {lines[i].strip()[:95]}')

