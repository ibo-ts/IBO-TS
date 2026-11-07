import os

for root, dirs, files in os.walk('.'):
    for f in files:
        if f.startswith('.env'):
            p = os.path.join(root, f)
            print('=== File:', p)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                for line in fp:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    if '=' in line:
                        k, v = line.split('=', 1)
                        if any(s in k.lower() for s in ['secret', 'key', 'pass', 'token']):
                            print(f'  {k} = ***MASKED*** (len {len(v)})')
                        else:
                            print(f'  {k} = {v}')

