import urllib.request
import re
import os
import shutil

ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
url = 'https://fonts.googleapis.com/css2?family=Readex+Pro:wght@400;500;600;700;800;900&family=Outfit:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@600;700;800&display=swap'

req = urllib.request.Request(url, headers={'User-Agent': ua})
css_content = urllib.request.urlopen(req, timeout=15).read().decode('utf-8')

font_dir = os.path.abspath('frontend/public/assets/fonts')
os.makedirs(font_dir, exist_ok=True)

blocks = re.findall(r'@font-face\s*\{([^}]+)\}', css_content)
print(f'Total font-face blocks found: {len(blocks)}')

generated_css = []

for i, block in enumerate(blocks):
    fam_m = re.search(r'font-family:\s*[\'"]?([^\'";]+)[\'"]?', block)
    weight_m = re.search(r'font-weight:\s*(\d+)', block)
    src_m = re.search(r'url\((https://[^\)]+\.woff2)\)', block)
    unicode_m = re.search(r'unicode-range:\s*([^;]+);', block)
    
    if fam_m and weight_m and src_m:
        fam = fam_m.group(1).replace("'", "").replace('"', '').strip()
        weight = weight_m.group(1).strip()
        src_url = src_m.group(1).strip()
        ur = unicode_m.group(1).strip() if unicode_m else ''
        
        # Determine subset
        if '0600-06ff' in ur.lower():
            subset = 'arabic'
        elif '0100-02ba' in ur.lower() or '0100-02af' in ur.lower():
            subset = 'latin-ext'
        else:
            subset = 'latin'
            
        clean_fam = fam.replace(' ', '')
        fname = f"{clean_fam}-{subset}-{weight}.woff2"
        filepath = os.path.join(font_dir, fname)
        
        if not os.path.exists(filepath):
            try:
                data = urllib.request.urlopen(urllib.request.Request(src_url, headers={'User-Agent': ua}), timeout=15).read()
                with open(filepath, 'wb') as f:
                    f.write(data)
                print(f'Downloaded {fname} ({len(data)} bytes)')
            except Exception as e:
                print(f'Failed to download {fname}: {e}')
        
        rule = f"""@font-face {{
  font-family: '{fam}';
  font-style: normal;
  font-weight: {weight};
  font-display: swap;
  src: url('/assets/fonts/{fname}') format('woff2');"""
        if ur:
            rule += f"\n  unicode-range: {ur};"
        rule += "\n}"
        generated_css.append(rule)

# Also copy to backend/static/assets/fonts
backend_font_dir = os.path.abspath('backend/static/assets/fonts')
os.makedirs(backend_font_dir, exist_ok=True)
for item in os.listdir(font_dir):
    if item.endswith('.woff2'):
        shutil.copy2(os.path.join(font_dir, item), os.path.join(backend_font_dir, item))

with open('frontend/src/fonts_local.css', 'w', encoding='utf-8') as f:
    f.write('\n\n'.join(generated_css))

print('Finished generating local fonts and CSS!')
