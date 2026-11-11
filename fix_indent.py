"""Fix all mangled Persian text and indentation issues in auth_routes.py."""
import io

p = 'api/routes/auth_routes.py'
with io.open(p, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Fix line 206 (0-indexed 205) - missing indentation
lines[205] = '    user = result.scalar_one_or_none()\n'

with io.open(p, 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('Fixed indentation on line 206')