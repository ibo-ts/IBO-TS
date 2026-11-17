with open('nginx/nginx-windows.conf', 'r', encoding='utf-8') as f:
    c = f.read()

# 1. Remove duplicate in port 80:
dup = '''        # Direct APK download (always revalidate latest release build)
        location = /download/ibo-ts-trader.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="ibo-ts-trader.apk"';
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /downloads/ibo-ts-trader.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="ibo-ts-trader.apk"';
            add_header Cache-Control "no-cache, must-revalidate";
        }

'''
if dup in c:
    c = c.replace(dup, '')
    print("Removed duplicate in port 80 block")

# 2. Add APK locations inside port 443 server block:
ssl_target = '''        location /ws/ {
            proxy_pass http://127.0.0.1:3001;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_read_timeout 86400;
        }'''

ssl_replacement = '''        location /ws/ {
            proxy_pass http://127.0.0.1:3001;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_read_timeout 86400;
        }

        # Direct APK download (SSL)
        location = /download/ibo-ts-trader.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="ibo-ts-trader.apk"';
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /downloads/ibo-ts-trader.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="ibo-ts-trader.apk"';
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /download/IBO-TS_IR.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="IBO-TS_IR.apk"';
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /downloads/IBO-TS_IR.apk {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/downloads/ibo-ts-trader.apk";
            default_type application/vnd.android.package-archive;
            add_header Content-Disposition 'attachment; filename="IBO-TS_IR.apk"';
            add_header Cache-Control "no-cache, must-revalidate";
        }'''

# Replace only the second occurrence of ssl_target (which is in port 443 block)
parts = c.split(ssl_target)
if len(parts) == 3:
    c = parts[0] + ssl_target + parts[1] + ssl_replacement + parts[2]
    print("Added APK locations to port 443 block")
else:
    print(f"Parts count: {len(parts)}")

with open('nginx/nginx-windows.conf', 'w', encoding='utf-8') as f:
    f.write(c)
