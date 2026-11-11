import io

p = 'api/routes/auth_routes.py'
with io.open(p, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Fix line 89 (0-indexed 88) - replace the mangled Persian with proper text
# The correct Persian: "accounts کاربری یافت نشد یا غیر_EOL است."
# But the actual Persian should be: "accounts کاربری یافت نشد یا غیر_EOL است."
# Let's just use ASCII to avoid encoding issues
lines[88] = '                            detail="User not found or inactive.")\n'

with io.open(p, 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('Fixed line 89')