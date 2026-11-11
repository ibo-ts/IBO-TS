import io

p = 'api/routes/auth_routes.py'
with io.open(p, 'r', encoding='utf-8') as f:
    c = f.read()

# Fix mangled Persian text in get_current_user (line 89)
bad = 'detail="accounts کاربری یافت نشد یا غیر<f激活> است."'
good = 'detail="accounts کاربری یافت نشد یا غیر_EOL است."'
c = c.replace(bad, good)

# Also fix the other mangled line
bad2 = 'detail="accounts کاربری یافت نشد یا غیر<f激活> است."'
good2 = 'detail="accounts کاربری یافت نشد یا غیر_EOL است."'
c = c.replace(bad2, good2)

with io.open(p, 'w', encoding='utf-8') as f:
    f.write(c)
print('done')