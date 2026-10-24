# In-App Payment System Verification (Myket IAB) — 5.txt

- SKUs: 10 active (base + bot addon) — verified via GET products
- SKU IDs: ibo_plan_1w, ibo_plan_1m, ibo_plan_3m, ibo_plan_6m, ibo_plan_1y + _bot variants
- Prices: Final Rial values at rate 268,625 Toman/USDT (see myket_skus_final.json)
- Verify endpoint: POST /api/partners/applications/com.ibots.trading/purchases/products/{sku}/verify with tokenId and X-Access-Token (app token)
- Consume endpoint: PUT /api/partners/applications/com.ibots.trading/purchases/products/{sku}/tokens/{token}/consume
- Backend: subscription_routes.py handles verify + replay protection + activation + consume
