import urllib.request
import ssl
import json
import re
import os

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

targets = {
    'antigravity': 'https://antigravity.google/',
    'deepmind': 'https://deepmind.google/',
    'stitch': 'https://stitch.withgoogle.com/'
}

output_dir = r"C:\Users\Administrator\Downloads\IBO-TS\extracted_designs"
os.makedirs(output_dir, exist_ok=True)

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

for name, url in targets.items():
    print(f"\n========================================================")
    print(f"FETCHING TARGET: {name.upper()} ({url})")
    print(f"========================================================")
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
            html = resp.read().decode('utf-8', 'replace')
            final_url = resp.geturl()
            print(f"[OK] Response: {resp.status}, Final URL: {final_url}, Size: {len(html)} bytes")
            
            raw_file = os.path.join(output_dir, f"{name}_raw.html")
            with open(raw_file, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"[OK] Saved raw HTML: {raw_file}")
            
            title_m = re.search(r'<title[^>]*>(.*?)</title>', html, re.I | re.S)
            title = title_m.group(1).strip() if title_m else "N/A"
            print(f"  Title: {title}")
            
            # Extract meta description
            desc_m = re.search(r'<meta[^>]+name=[\'"]description[\'"][^>]+content=[\'"](.*?)[\'"]', html, re.I)
            if not desc_m:
                desc_m = re.search(r'<meta[^>]+content=[\'"](.*?)[\'"][^>]+name=[\'"]description[\'"]', html, re.I)
            desc = desc_m.group(1).strip() if desc_m else "N/A"
            print(f"  Description: {desc[:150]}")
            
            # Extract inline style blocks & external css
            css_links = re.findall(r'<link[^>]+href=[\'"]([^\'"]+?\.css[^\'"]*?)[\'"]', html, re.I)
            inline_styles = re.findall(r'<style[^>]*>(.*?)</style>', html, re.I | re.S)
            print(f"  External CSS count: {len(css_links)}")
            print(f"  Inline style blocks: {len(inline_styles)}")
            
            # Save CSS links
            summary = {
                'name': name,
                'url': url,
                'final_url': final_url,
                'title': title,
                'description': desc,
                'css_links': css_links[:15],
                'inline_style_bytes': sum(len(s) for s in inline_styles)
            }
            with open(os.path.join(output_dir, f"{name}_summary.json"), "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
                
    except Exception as e:
        print(f"[ERROR] Failed fetching {name} ({url}): {e}")

print("\n[ALL FETCH ATTEMPTS COMPLETED]")

