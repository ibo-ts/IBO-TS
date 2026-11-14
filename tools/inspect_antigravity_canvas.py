import os
import re

path = r"C:\Users\Administrator\Downloads\IBO-TS\extracted_designs\antigravity_raw.html"
with open(path, "r", encoding="utf-8", errors="replace") as f:
    c = f.read()

scripts = re.findall(r'<script[^>]*src=[\'"]([^\'"]+)[\'"]', c, re.I)
print(f"Scripts found in antigravity_raw.html ({len(scripts)}):")
for s in scripts:
    print(" ", s)

canvases = re.findall(r'<canvas[^>]*.*?</canvas>', c, re.I | re.S)
if not canvases:
    canvases = re.findall(r'<canvas[^>]*>', c, re.I)
print("Canvases found:", canvases)

# Look for tags or IDs related to background or grid or particles
grid_elements = re.findall(r'<div[^>]+id=[\'"][^\'"]*(?:grid|particle|canvas|interactive|hero|dots|mesh)[^\'"]*[\'"][^>]*>', c, re.I)
print("Grid/Canvas/Particle div IDs:", grid_elements)

# Download external JS scripts from antigravity
import urllib.request
import ssl
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

out_js_dir = r"C:\Users\Administrator\Downloads\IBO-TS\extracted_designs\antigravity_js"
os.makedirs(out_js_dir, exist_ok=True)

for idx, s in enumerate(scripts):
    full_url = s if s.startswith("http") else ("https://antigravity.google" + s if s.startswith("/") else "https://antigravity.google/" + s)
    if "antigravity" in full_url or full_url.startswith("/"):
        try:
            req = urllib.request.Request(full_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, context=ctx, timeout=10) as resp:
                js_code = resp.read().decode('utf-8', 'replace')
                fn = os.path.basename(full_url.split("?")[0])
                if not fn.endswith(".js"): fn += f"_{idx}.js"
                with open(os.path.join(out_js_dir, fn), "w", encoding="utf-8") as f_out:
                    f_out.write(js_code)
                print(f"  [SAVED JS] {fn} ({len(js_code):,} bytes)")
                
                # Check for canvas, particle, mouse, spring, requestAnimationFrame
                matches = re.findall(r'(?:requestAnimationFrame|canvas|particle|repel|spring|mouse|touch|gl_|webgl)', js_code, re.I)
                print(f"    Keywords in {fn}: {set(matches)}")
        except Exception as e:
            print(f"  Failed downloading {full_url}: {e}")

