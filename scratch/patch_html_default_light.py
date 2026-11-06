import os

files = []
for root, dirs, filenames in os.walk('backend/static'):
    for fn in filenames:
        if fn.endswith('.html'):
            files.append(os.path.join(root, fn))

target_inline = "var t=s||(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');"
replacement_inline = "var t=s||'light';"

target_critical = "html{background-color:#0B0E14}"
replacement_critical = "html{background-color:#FFFFFF}"

count_inline = 0
count_crit = 0

for fpath in files:
    with open(fpath, 'r', encoding='utf-8') as f:
        c = f.read()
    
    modified = False
    if target_inline in c:
        c = c.replace(target_inline, replacement_inline)
        count_inline += 1
        modified = True
    
    if target_critical in c:
        c = c.replace(target_critical, replacement_critical)
        count_crit += 1
        modified = True
    
    if modified:
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(c)

print(f'Patched {count_inline} HTML files for default light theme inline script')
print(f'Patched {count_crit} HTML files for critical HTML background default light')

