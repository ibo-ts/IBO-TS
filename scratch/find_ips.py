import os
import re

ip_regex = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')

ignored_dirs = {
    '.git', '.venv', 'node_modules', '__pycache__', 'scratch',
    'build', '.gradle', 'dist', '.idea'
}

found = {}
for root, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if d not in ignored_dirs]
    for f in files:
        if f.endswith(('.png', '.jpg', '.jpeg', '.gif', '.ico', '.exe', '.dll', '.so', '.pyc', '.apk', '.jar', '.aar', '.zip', '.tar', '.gz')):
            continue
        p = os.path.join(root, f)
        try:
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                for line_no, line in enumerate(fp, 1):
                    for ip in ip_regex.findall(line):
                        if ip.startswith(('127.', '0.0.0.0', '192.168.', '10.', '172.')):
                            continue
                        # ignore common version numbers like 1.2.3.4
                        parts = [int(x) for x in ip.split('.')]
                        if any(x > 255 for x in parts):
                            continue
                        found.setdefault(ip, []).append((p, line_no, line.strip()[:100]))
        except Exception:
            pass

for ip, occs in found.items():
    print(f'IP: {ip} ({len(occs)} occurrences)')
    for p, ln, l in occs[:10]:
        print(f'  {p}:{ln} -> {l}')

