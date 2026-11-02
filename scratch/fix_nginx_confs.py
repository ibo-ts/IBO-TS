# -*- coding: utf-8 -*-

# 1. Update nginx-windows.conf
with open("nginx/nginx-windows.conf", "r", encoding="utf-8") as f:
    conf_win = f.read()

old_block = """        # APK download
        location /download/ {
            proxy_pass http://127.0.0.1:3001;
        }"""

new_block = """        # Direct APK download
        location = /download/ibo-ts-trader.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="ibo-ts-trader.apk"';
            add_header Cache-Control "public, max-age=86400";
        }
        location = /downloads/ibo-ts-trader.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="ibo-ts-trader.apk"';
            add_header Cache-Control "public, max-age=86400";
        }

        # Direct download landing page
        location = /download {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/download.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /download/ {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/download.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }"""

conf_win_norm = conf_win.replace("\r\n", "\n")
if old_block in conf_win_norm:
    conf_win_norm = conf_win_norm.replace(old_block, new_block, 1)
    with open("nginx/nginx-windows.conf", "w", encoding="utf-8") as f:
        f.write(conf_win_norm)
    print("nginx/nginx-windows.conf updated.")
else:
    print("old_block not found in nginx/nginx-windows.conf")

# 2. Update nginx/nginx.conf (remove extra brace if present)
with open("nginx/nginx.conf", "r", encoding="utf-8") as f:
    conf_linux = f.read()

conf_linux_norm = conf_linux.replace("\r\n", "\n")
extra_brace_target = """        # APK download & download landing
        location ~ ^/download(/.*)?$ {
            proxy_pass http://$backend_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
        }"""

fixed_linux_target = """        # APK download & download landing
        location ~ ^/download(/.*)?$ {
            proxy_pass http://$backend_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-Proto $scheme;
        }"""

if extra_brace_target in conf_linux_norm:
    conf_linux_norm = conf_linux_norm.replace(extra_brace_target, fixed_linux_target, 1)
    with open("nginx/nginx.conf", "w", encoding="utf-8") as f:
        f.write(conf_linux_norm)
    print("nginx/nginx.conf extra brace fixed.")

