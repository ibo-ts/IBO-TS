import httpx
import re

files = [
    "chunk-ZPJOTUYH.js",
    "chunk-CQW4RAYS.js",
    "chunk-TPBAZYIQ.js",
    "chunk-NRTKSAES.js",
    "chunk-BWIZFNNK.js",
    "chunk-D2O6JWEM.js",
    "chunk-LSE57SPB.js",
    "chunk-V2BZRMFM.js",
    "chunk-KWMXEZ63.js",
    "chunk-L6JLULQL.js"
]

def find_dynamic_imports():
    with httpx.Client(timeout=30.0) as client:
        for f in files:
            url = f"https://developer.myket.ir/fa/{f}"
            r = client.get(url)
            text = r.text
            imports = set(re.findall(r'import\(["\'](\./[^"\']+)["\']\)', text))
            if imports:
                print(f"=== {f} imports: ===")
                for imp in sorted(imports):
                    print("  ", imp)

if __name__ == "__main__":
    find_dynamic_imports()

