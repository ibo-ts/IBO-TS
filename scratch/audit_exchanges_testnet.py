import re, os

exchanges = {
    "binance": "backend/exchanges/international/binance/adapter.py",
    "bybit": "backend/exchanges/international/bybit/adapter.py",
    "bingx": "backend/exchanges/international/bingx/adapter.py",
    "bitunix": "backend/exchanges/international/bitunix/adapter.py",
    "coinex": "backend/exchanges/international/coinex/adapter.py",
    "gateio": "backend/exchanges/international/gateio/adapter.py",
    "htx": "backend/exchanges/international/htx/adapter.py",
    "lbank": "backend/exchanges/international/lbank/adapter.py",
    "toobit": "backend/exchanges/international/toobit/adapter.py",
    "nobitex": "backend/exchanges/iranian/nobitex/adapter.py",
    "ramzinex": "backend/exchanges/iranian/ramzinex/adapter.py",
    "bitpin": "backend/exchanges/iranian/bitpin/adapter.py",
    "abantether": "backend/exchanges/iranian/abantether/adapter.py",
    "bit24": "backend/exchanges/iranian/bit24/adapter.py",
    "arzplus": "backend/exchanges/iranian/arzplus/adapter.py",
    "bitbarg": "backend/exchanges/iranian/bitbarg/adapter.py",
    "okexchange": "backend/exchanges/iranian/okexchange/adapter.py",
    "rastin": "backend/exchanges/iranian/rastin/adapter.py"
}

print(f"{'Exchange':<15} | {'Supports Testnet':<16} | {'Testnet Spot URL':<35} | {'Testnet Futures URL':<35}")
print("-" * 110)

for name, path in exchanges.items():
    with open(path, 'r', encoding='utf-8') as f:
        c = f.read()
    
    st = re.search(r'supports_testnet\s*=\s*(True|False)', c)
    st_val = st.group(1) if st else "N/A"
    
    t_spot = re.search(r'testnet_spot_url\s*=\s*["\']([^"\']+)["\']', c)
    t_spot_val = t_spot.group(1) if t_spot else "-"
    
    t_fut = re.search(r'testnet_futures_url\s*=\s*["\']([^"\']+)["\']', c)
    t_fut_val = t_fut.group(1) if t_fut else "-"
    
    print(f"{name:<15} | {st_val:<16} | {t_spot_val:<35} | {t_fut_val:<35}")

