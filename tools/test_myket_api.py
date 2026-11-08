import httpx
import json

token = 'app_v1_153a062c-f942-46d3-8d40-a1923044be56'
pkg = 'com.ibots.trading'

headers = {
    'X-Access-Token': token,
    'Accept': 'application/json',
    'User-Agent': 'IBO-TS-Backend/1.0'
}

url = f'https://developer.myket.ir/api/partners/applications/{pkg}/products'

with httpx.Client(timeout=10.0) as client:
    r = client.get(url, headers=headers)
    print("STATUS:", r.status_code)
    data = r.json()
    print("NUMBER OF SKUS:", len(data.get("skus", [])))
    print("-" * 60)
    for p in data.get("skus", []):
        print(f"SKU: {p.get('skuId')} | Price: {p.get('price'):,} Rial | Active: {p.get('isActive')}")
        print(f"     Title: {p.get('farsiTitle')}")
