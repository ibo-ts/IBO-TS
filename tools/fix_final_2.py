import glob
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
en_dirs = [repo_root / 'backend' / 'static' / 'en', repo_root / 'pages' / 'en', repo_root / 'pages' / 'static' / 'en']

for ed in en_dirs:
    for p in ed.rglob('*.html'):
        c = p.read_text(encoding='utf-8', errors='ignore')
        orig = c
        c = c.replace(')} ترید`', ')} Trades`')
        c = c.replace("' روز'", "' days'")
        c = c.replace('" روز"', '" days"')
        c = c.replace(' روز ', ' days ')
        if c != orig:
            p.write_text(c, encoding='utf-8')
            print('Fixed in:', p)
