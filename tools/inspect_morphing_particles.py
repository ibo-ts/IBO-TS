import os
import re

js_dir = r"C:\Users\Administrator\Downloads\IBO-TS\extracted_designs\antigravity_js"

for fn in ["MainParticlesComponent.astro_astro_type_script_index_0_lang.Cr9vcqqS.js", 
           "MorphingParticlesComponent.astro_astro_type_script_index_0_lang.Cbj7bMvF.js"]:
    fp = os.path.join(js_dir, fn)
    with open(fp, "r", encoding="utf-8", errors="replace") as f:
        code = f.read()
    print(f"\n========================================================")
    print(f"INSPECTING: {fn} ({len(code):,} bytes)")
    print(f"========================================================")
    
    # Search for canvas creation, shaders, particle count, text rendering
    print("Canvas / GL mentions:")
    gl_matches = re.findall(r'.{0,40}(?:getContext|createShader|particle|radius|repulsion|spring|mouse|touch|color|theme|morph|text).{0,40}', code, re.I)
    for m in gl_matches[:12]:
        print("  ", m.strip().replace("\n", " "))
        
    # Search for colors
    colors = set(re.findall(r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b', code))
    rgbs = set(re.findall(r'rgba?\([^\)]+\)', code))
    print(f"Colors ({len(colors)} hex, {len(rgbs)} rgb):", list(colors)[:8], list(rgbs)[:6])

