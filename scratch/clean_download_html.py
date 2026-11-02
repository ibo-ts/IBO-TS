# -*- coding: utf-8 -*-

with open("backend/static/download.html", "r", encoding="utf-8") as f:
    content = f.read()

# Replace Persian text parentheses with brackets or clean text
replacements = [
    ("(APK)", "[APK]"),
    ("(PWA)", "[PWA]"),
    ("(Vault)", "[Vault]"),
    ("(1% تا 100%)", "[1% تا 100%]"),
    ("(بدون لینک حدسی/جعلی)", "[بدون لینک حدسی/جعلی]"),
    ('href="/download/ibo-ts-trader.apk" class="btn btn-primary btn-lg dl-store-btn"', 'href="/download/ibo-ts-trader.apk" download="ibo-ts-trader.apk" class="btn btn-primary btn-lg dl-store-btn"'),
]

for old, new in replacements:
    if old in content:
        content = content.replace(old, new)
        print(f"Replaced: {old} -> {new}")

with open("backend/static/download.html", "w", encoding="utf-8") as f:
    f.write(content)

print("download.html cleaned up successfully.")

