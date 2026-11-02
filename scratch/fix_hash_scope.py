# -*- coding: utf-8 -*-

with open("backend/static/js/app.js", "r", encoding="utf-8") as f:
    content = f.read()

target = """  checkAuth();

  try {
    if (hash === 'dashboard') showDashboardView();
    if (hash === 'profile') showProfileView();
  } catch (e) {}"""

replacement = """  checkAuth();

  try {
    const currentHash = (location.hash || '').replace(/^#/, '');
    if (currentHash === 'dashboard') showDashboardView();
    if (currentHash === 'profile') showProfileView();
  } catch (e) {}"""

content_norm = content.replace("\r\n", "\n")
if target in content_norm:
    content_norm = content_norm.replace(target, replacement, 1)
    with open("backend/static/js/app.js", "w", encoding="utf-8") as f:
        f.write(content_norm)
    print("Fixed scope of hash in initApp().")
else:
    print("target not found")

