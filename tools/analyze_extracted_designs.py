import os
import re
import json
import urllib.request
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base_dir = r"C:\Users\Administrator\Downloads\IBO-TS\extracted_designs"

def analyze_file(name, filename):
    filepath = os.path.join(base_dir, filename)
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return None
    
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
        
    print(f"\n========================================================")
    print(f"DEEP DESIGN SYSTEM ANALYSIS: {name.upper()}")
    print(f"========================================================")
    print(f"Total HTML Size: {len(content):,} bytes")
    
    # 1. Colors & Gradients
    hex_colors = set(re.findall(r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b', content))
    rgb_colors = set(re.findall(r'rgba?\([^\)]+\)', content))
    gradients = set(re.findall(r'(?:linear|radial|conic)-gradient\([^\)]+\)', content))
    print(f"Colors detected: {len(hex_colors)} HEX, {len(rgb_colors)} RGB/RGBA, {len(gradients)} Gradients")
    print(f"Sample HEX: {list(hex_colors)[:12]}")
    
    # 2. CSS Custom Properties / Variables
    css_vars = set(re.findall(r'--[a-zA-Z0-9_-]+', content))
    print(f"CSS Variables found: {len(css_vars)}")
    if css_vars:
        print(f"Sample CSS Variables: {list(css_vars)[:15]}")
        
    # 3. Fonts & Typography
    fonts = set(re.findall(r'font-family\s*:\s*([^;\}]+)', content, re.I))
    web_fonts = set(re.findall(r'https?://fonts\.(?:googleapis|gstatic)\.com/[^\s"\'\)]+', content))
    print(f"Font Families declared: {len(fonts)}")
    if fonts:
        print(f"Sample Fonts: {list(fonts)[:6]}")
    if web_fonts:
        print(f"Web Font Links: {list(web_fonts)[:4]}")
        
    # 4. Key UI Elements & Classes
    classes = set(re.findall(r'class=[\'"]([^\'"]+)[\'"]', content))
    all_class_tokens = set()
    for c in classes:
        all_class_tokens.update(c.split())
    print(f"Unique CSS Classes: {len(all_class_tokens)}")
    
    card_classes = [c for c in all_class_tokens if any(w in c.lower() for w in ['card', 'box', 'panel', 'tile', 'bento', 'item', 'surface', 'container'])]
    btn_classes = [c for c in all_class_tokens if any(w in c.lower() for w in ['btn', 'button', 'cta', 'action', 'pill', 'badge', 'chip'])]
    nav_classes = [c for c in all_class_tokens if any(w in c.lower() for w in ['nav', 'header', 'menu', 'bar', 'dock', 'drawer', 'tab'])]
    
    print(f"  Card/Surface Classes ({len(card_classes)}): {card_classes[:10]}")
    print(f"  Button/CTA Classes ({len(btn_classes)}): {btn_classes[:10]}")
    print(f"  Nav/Header Classes ({len(nav_classes)}): {nav_classes[:10]}")
    
    # Check if there are external stylesheets to download & parse
    css_links = re.findall(r'<link[^>]+href=[\'"]([^\'"]+?\.css[^\'"]*?)[\'"]', content, re.I)
    print(f"External Stylesheets: {len(css_links)}")
    
    css_content = ""
    for idx, link in enumerate(css_links[:5]):
        full_url = link if link.startswith('http') else ('https://antigravity.google' + link if link.startswith('/') else link)
        if full_url.startswith('http'):
            try:
                req = urllib.request.Request(full_url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
                    sub_css = r.read().decode('utf-8', 'replace')
                    css_content += "\n" + sub_css
                    print(f"  [DOWNLOADED CSS #{idx+1}] {full_url[:80]} ({len(sub_css):,} bytes)")
            except Exception as ex:
                pass
                
    if css_content:
        sub_vars = set(re.findall(r'--[a-zA-Z0-9_-]+', css_content))
        print(f"  Variables in external CSS: {len(sub_vars)}")
        print(f"  Sample external variables: {list(sub_vars)[:12]}")
        with open(os.path.join(base_dir, f"{name}_styles.css"), "w", encoding="utf-8") as f_css:
            f_css.write(css_content)

analyze_file('antigravity', 'antigravity_raw.html')
analyze_file('deepmind', 'deepmind_raw.html')
analyze_file('stitch', 'stitch_raw.html')

