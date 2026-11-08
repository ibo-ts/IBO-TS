with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'\[data-theme=["\']?dark["\']?\][^{]*bot-addon-selector-card', text)
print("bot-addon-selector-card dark rules:", len(matches))
