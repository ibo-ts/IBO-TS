import httpx
import json

TOKEN = "96072780-2275-4eb4-b6bc-c9c4c0db1167"
PKG = "com.ibots.trading"

headers = {
    "X-Access-Token": TOKEN,
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "IBO-TS/1.0"
}

def inspect_bundles():
    url = f"https://developer.myket.ir/api/partners/applications/{PKG}/release-bundle"
    r = httpx.get(url, headers=headers)
    print("GET release-bundle Status:", r.status_code)
    data = r.json()
    for rel in data.get("releases", []):
        print(f"ID: {rel.get('id')} | Title: {rel.get('title')} | Status: {rel.get('status')} | Created: {rel.get('createdAt')}")
        for v in rel.get("versions", []):
            print(f"   VersionCode: {v.get('versionCode')} | State: {v.get('approvalState')} | Size: {v.get('fileSize')}")
            print(f"   Translations: {v.get('translationInfos')}")

def inspect_products():
    url = f"https://developer.myket.ir/api/partners/applications/{PKG}/products"
    r = httpx.get(url, headers=headers)
    print("\nGET products Status:", r.status_code)
    data = r.json()
    print("Total SKUs:", len(data.get("skus", [])))
    for p in data.get("skus", []):
        print(f"   SKU: {p.get('skuId')} | Price: {p.get('price'):,} Rial | Active: {p.get('isActive')}")
        print(f"        Title: {p.get('farsiTitle')}")

if __name__ == "__main__":
    inspect_bundles()
    inspect_products()

