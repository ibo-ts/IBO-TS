with open('backend/api/app.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """_STATIC_PAGES = {
    "/features": "features.html",
    "/signals": "signals.html",
    "/performance": "performance.html",
    "/pricing": "pricing.html",
    "/faq": "faq.html",
    "/support": "support.html",
    "/terms": "terms.html",
    "/privacy": "privacy.html",
    "/download": "download.html",
    "/settings": "settings.html",
    "/about": "about.html",
    "/ai": "ai.html",
}"""

replacement = """_STATIC_PAGES = {
    "/features": "features.html",
    "/signals": "signals.html",
    "/performance": "performance.html",
    "/pricing": "pricing.html",
    "/faq": "faq.html",
    "/support": "support.html",
    "/terms": "terms.html",
    "/privacy": "privacy.html",
    "/download": "download.html",
    "/settings": "settings.html",
    "/about": "about.html",
    "/ai": "ai.html",
    "/dashboard": "dashboard.html",
    "/profile": "profile.html",
}"""

text_crlf = text.replace('\r\n', '\n')
if target in text_crlf:
    text_crlf = text_crlf.replace(target, replacement)
    with open('backend/api/app.py', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(text_crlf)
    print('Updated _STATIC_PAGES in app.py successfully')
else:
    print('Target not found')
