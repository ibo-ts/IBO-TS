# -*- coding: utf-8 -*-
with open("backend/api/app.py", "r", encoding="utf-8") as f:
    content = f.read()

target1 = '@app.get("/download/ibo-ts-trader.apk", include_in_schema=False)\nasync def download_apk():'
repl1 = '@app.get("/download/ibo-ts-trader.apk", include_in_schema=False)\n@app.get("/downloads/ibo-ts-trader.apk", include_in_schema=False)\nasync def download_apk():'

target2 = 'app.get(path, include_in_schema=False)(_make())'
repl2 = 'app.get(path, include_in_schema=False)(_make())\n        if path != "/":\n            app.get(path + "/", include_in_schema=False)(_make())'

content_norm = content.replace("\r\n", "\n")
if target1 in content_norm:
    content_norm = content_norm.replace(target1, repl1, 1)
    print("Replaced download_apk routes.")
else:
    print("target1 not found")

if target2 in content_norm:
    content_norm = content_norm.replace(target2, repl2, 1)
    print("Replaced static pages registration.")
else:
    print("target2 not found")

with open("backend/api/app.py", "w", encoding="utf-8") as f:
    f.write(content_norm)

print("backend/api/app.py updated successfully.")

