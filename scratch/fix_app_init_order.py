# -*- coding: utf-8 -*-

with open("backend/static/js/app.js", "r", encoding="utf-8") as f:
    content = f.read()

old_block = """    if (hash === 'dashboard') showDashboardView();

    if (hash === 'profile') showProfileView();

  } catch (e) {}

  checkAuth();

  initProfileView();"""

new_block = """  } catch (e) {}

  checkAuth();

  try {
    if (hash === 'dashboard') showDashboardView();
    if (hash === 'profile') showProfileView();
  } catch (e) {}

  initProfileView();"""

content_norm = content.replace("\r\n", "\n")

import re
pattern = re.compile(
    r"if \(hash === 'dashboard'\) showDashboardView\(\);\s*if \(hash === 'profile'\) showProfileView\(\);\s*\}\s*catch\s*\(e\)\s*\{\}\s*checkAuth\(\);\s*initProfileView\(\);",
    re.MULTILINE
)

if pattern.search(content_norm):
    content_norm = pattern.sub(new_block, content_norm, count=1)
    with open("backend/static/js/app.js", "w", encoding="utf-8") as f:
        f.write(content_norm)
    print("Fixed checkAuth() order before showDashboardView().")
else:
    print("Pattern not found!")

