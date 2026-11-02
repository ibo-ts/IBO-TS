with open('nginx/nginx-windows.conf', 'r', encoding='utf-8') as f:
    text = f.read()

target = """        # Direct download landing page
        location = /download {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/download.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /download/ {
            return 301 /download;
        }"""

replacement = """        # Direct download landing page
        location = /download {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/download.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /download/ {
            return 301 /download;
        }

        # Dedicated Dashboard workspace page
        location = /dashboard {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/dashboard.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /dashboard/ {
            return 301 /dashboard;
        }

        # Dedicated Profile & identity management page
        location = /profile {
            alias "C:/Users/Administrator/Downloads/IBO-TS/backend/static/profile.html";
            default_type text/html;
            add_header Cache-Control "no-cache, must-revalidate";
        }
        location = /profile/ {
            return 301 /profile;
        }"""

text_norm = text.replace('\r\n', '\n')
target_norm = target.replace('\r\n', '\n')
replacement_norm = replacement.replace('\r\n', '\n')

if target_norm in text_norm:
    text_norm = text_norm.replace(target_norm, replacement_norm)
    with open('nginx/nginx-windows.conf', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(text_norm)
    print('Updated nginx-windows.conf successfully')
else:
    print('Target not found')
