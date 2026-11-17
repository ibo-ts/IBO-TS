with open('nginx/nginx-windows.conf', 'r', encoding='utf-8') as f:
    c = f.read()

target = '''        location /ws/ {
            proxy_pass http://127.0.0.1:3001;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_read_timeout 86400;
        }'''

replacement = '''        location /ws/ {
            proxy_pass http://127.0.0.1:3001;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_read_timeout 86400;
        }

        # Direct APK download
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

if target in c:
    c = c.replace(target, replacement, 1)
    with open('nginx/nginx-windows.conf', 'w', encoding='utf-8') as f:
        f.write(c)
    print('Updated nginx-windows.conf successfully!')
else:
    print('Target not found')
