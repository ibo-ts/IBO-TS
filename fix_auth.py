import io

p = 'api/routes/auth_routes.py'
with io.open(p, 'r', encoding='utf-8') as f:
    c = f.read()

bad = 'detail="계정 کاربری یافت نشد یا غیر<f激活> است."'
good = 'detail="accounts کاربری یافت نشد یا غیر_EOL است."'
c = c.replace(bad, good)

with io.open(p, 'w', encoding='utf-8') as f:
    f.write(c)
print('done')