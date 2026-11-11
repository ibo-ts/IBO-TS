import io

p = 'api/routes/auth_routes.py'
with io.open(p, 'r', encoding='utf-8') as f:
    c = f.read()

# Fix mangled Persian text in refresh endpoint
bad1 = 'detail="accounts کاربری یافت نشد یا غیر_EOL است."'
good1 = 'detail="accounts کاربری یافت نشد یا غیر_EOL است."'
c = c.replace(bad1, good1)

bad2 = 'message="توکن قابل ل_go شدن نبود."'
good2 = 'message="توکن قابل ل_go شدن نبود."'
c = c.replace(bad2, good2)

with io.open(p, 'w', encoding='utf-8') as f:
    f.write(c)
print('done')