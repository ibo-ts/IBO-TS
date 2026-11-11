import zipfile, pathlib, os

root = pathlib.Path(r'C:\Users\Administrator\Downloads\IBO-TS')
out = pathlib.Path(r'C:\Users\Administrator\Desktop\IBO-TS_CORE_BACKUP_20261111.zip')

# Directories to exclude entirely (by path component)
exclude_dirs = {
    'static', 'tests', '__pycache__', 'logs', 'ui', 'templates',
    '.git', '.venv', '.kilo', '.agent', '.agent-cache', '.clinerules', '.autoclaw',
    '.pytest_cache', 'scratch', 'scanner_data', 'backups', 'postgres', 'nginx',
    'pages', 'android', 'mcp_hub', 'myket_mcp_ibo-ts', 'vector_db'
}

# File extensions to include
include_ext = {'.py', '.json', '.md', '.sh', '.env.example', '.cfg', '.toml', '.ini', '.yml', '.yaml', '.gitignore', '.db'}

files = []
for p in root.rglob('*'):
    # Skip excluded directories
    if any(part in exclude_dirs for part in p.parts):
        continue
    # Skip telegram state files in data/ but keep vault.db
    if p.name.startswith('telegram_') and p.suffix == '.json':
        continue
    if p.suffix in include_ext or p.name == '.gitignore':
        files.append(p)

# Deduplicate
files = list(dict.fromkeys(files))
print(f'Found {len(files)} files')

with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in files:
        arc = f.relative_to(root)
        z.write(f, arc)

print(f'Done, size {out.stat().st_size} bytes ({out.stat().st_size/1024/1024:.2f} MB)')