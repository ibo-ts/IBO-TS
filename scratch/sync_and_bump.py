import os
import shutil
import re

files_to_sync = [
    ('backend/static/index.html', 'pages/index.html'),
    ('backend/static/css/template.css', 'pages/css/template.css'),
    ('backend/static/css/template.css', 'pages/static/css/template.css'),
    ('backend/static/css/style.css', 'pages/css/style.css'),
    ('backend/static/css/style.css', 'pages/static/css/style.css'),
    ('backend/static/js/template.js', 'pages/js/template.js'),
    ('backend/static/js/template.js', 'pages/static/js/template.js'),
    ('backend/static/js/app.js', 'pages/js/app.js'),
    ('backend/static/js/app.js', 'pages/static/js/app.js'),
    ('backend/static/performance.html', 'pages/performance.html'),
]

for src, dst in files_to_sync:
    dst_dir = os.path.dirname(dst)
    if dst_dir and not os.path.exists(dst_dir):
        os.makedirs(dst_dir, exist_ok=True)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"Copied {src} -> {dst}")

old_ver_pattern = re.compile(r'\?v=20261031[a-z0-9]+')
new_ver = '?v=20261031w'

html_count = 0
for root, dirs, files in os.walk('.'):
    if '.venv' in root or '.git' in root or 'node_modules' in root:
        continue
    for file in files:
        if file.endswith('.html'):
            filepath = os.path.join(root, file)
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            if old_ver_pattern.search(content):
                new_content = old_ver_pattern.sub(new_ver, content)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                html_count += 1

print(f"Bumped cache version to {new_ver} across {html_count} HTML files.")
