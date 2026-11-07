import os, re

files = []
for root, dirs, filenames in os.walk('backend/static'):
    for fn in filenames:
        if fn.endswith('.html'):
            files.append(os.path.join(root, fn))

print(f'Total HTML files: {len(files)}')

white_cards = []
for fpath in files:
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Search for inline style background with white or #fff or #ffffff
    matches = re.findall(r'<([a-zA-Z0-9]+)[^>]*style="[^"]*background[^"]*(?:#fff|#ffffff|white)[^"]*"[^>]*>', content, re.IGNORECASE)
    if matches:
        print(f'{fpath}: {len(matches)} inline white backgrounds')
        for m in matches[:5]:
            print('   ', m[:100])

