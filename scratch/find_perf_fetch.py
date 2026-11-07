with open('backend/static/js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'fetch\([`"\']([^`"\']*performance[^`"\']*)[`"\']', text)
print('Fetch performance URLs:', matches)

