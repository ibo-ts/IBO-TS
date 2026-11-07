with open('backend/static/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(630, 655):
    print(f'{i+1}: {lines[i].strip()}')

