# -*- coding: utf-8 -*-
with open("nginx/nginx-windows.conf", "r", encoding="utf-8") as f:
    content = f.read()

old_s = """        location = /download/ {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/download.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }"""

new_s = """        location = /download/ {
            return 301 /download;
        }"""

content = content.replace("\r\n", "\n")
if old_s in content:
    content = content.replace(old_s, new_s, 1)
    with open("nginx/nginx-windows.conf", "w", encoding="utf-8") as f:
        f.write(content)
    print("nginx-windows.conf updated.")
else:
    print("old_s not found")

