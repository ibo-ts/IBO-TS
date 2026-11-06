with open('backend/static/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '31.6%' in l:
        for j in range(max(0, i-3), min(len(lines), i+8)):
            print(f'{j+1}: {lines[j].strip()}')
        print('='*50)

