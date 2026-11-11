import zipfile, pathlib, os

root = pathlib.Path(r'C:\Users\Administrator\Downloads\IBO-TS')
out = pathlib.Path(r'C:\Users\Administrator\Desktop\IBO-TS_CORE_BACKUP_20261111.zip')
excludes = {'static','tests','__pycache__','logs','live_trades','ui','templates','.git','.venv','.kilo','.agent','.agent-cache','.clinerules','.autoclaw'}
include_ext = {'.py','.json','.md','.sh','.env.example','.cfg','.toml','.ini','.yml','.yaml','.gitignore'}

files = []
for p in root.rglob('*'):
    if any(part in excludes for part in p.parts):
        continue
    if p.suffix in include_ext or p.name == '.gitignore':
        files.append(p)

print(f'Found {len(files)} files')
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in files:
        arc = f.relative_to(root)
        z.write(f, arc)
print(f'Done, size {out.stat().st_size} bytes ({out.stat().st_size/1024/1024:.2f} MB)')