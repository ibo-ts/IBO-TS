import pathlib, re
base = pathlib.Path(r"C:\Users\Administrator\Downloads\IBO-TS")
for rel in ["pages/pricing.html", "pages/static/pricing.html"]:
    p = base / rel
    s = p.read_text(encoding="utf-8")
    s = re.sub(r'<section class="container myket-hide" style="max-width:860px; padding-top:2rem;">.*?</section>\s*', '', s, count=1, flags=re.S)
    s = re.sub(r'<section class="container myket-hide" style="max-width:860px; padding-top:1rem;">.*?</section>\s*', '', s, count=1, flags=re.S)
    s = s.replace("loadPlans(); loadWallets(); loadOrders();", "loadPlans(); loadOrders();")
    p.write_text(s, encoding="utf-8")
    print("done", rel)
