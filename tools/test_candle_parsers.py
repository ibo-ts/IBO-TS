import urllib.request, json, ssl, time

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
headers = {'User-Agent': 'Mozilla/5.0'}

def parse_candles(ex, sym, tf='15m', limit=5):
    if ex == 'bitunix':
        url = f'https://fapi.bitunix.com/api/v1/futures/market/kline?symbol={sym}&interval={tf}&limit={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k['time']), 'o': float(k['open']), 'c': float(k['close'])} for k in reversed(r.get('data', []))]
    elif ex == 'binance':
        url = f'https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval={tf}&limit={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k[0]), 'o': float(k[1]), 'c': float(k[4])} for k in r]
    elif ex == 'bybit':
        by_tf = {'1m':'1','3m':'3','5m':'5','15m':'15','30m':'30','1h':'60','4h':'240','1d':'D'}.get(tf, '15')
        url = f'https://api.bybit.com/v5/market/kline?category=linear&symbol={sym}&interval={by_tf}&limit={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k[0]), 'o': float(k[1]), 'c': float(k[4])} for k in reversed(r.get('result', {}).get('list', []))]
    elif ex == 'bingx':
        bsym = sym if '-' in sym else (sym[:-4] + '-USDT' if sym.endswith('USDT') else sym)
        url = f'https://open-api.bingx.com/openApi/swap/v3/quote/klines?symbol={bsym}&interval={tf}&limit={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k['time']), 'o': float(k['open']), 'c': float(k['close'])} for k in r.get('data', [])]
    elif ex == 'gateio':
        gsym = sym if '_' in sym else (sym[:-4] + '_USDT' if sym.endswith('USDT') else sym)
        url = f'https://api.gateio.ws/api/v4/futures/usdt/candlesticks?contract={gsym}&interval={tf}&limit={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k['t'])*1000, 'o': float(k['o']), 'c': float(k['c'])} for k in r]
    elif ex == 'htx':
        hsym = sym if '-' in sym else (sym[:-4] + '-USDT' if sym.endswith('USDT') else sym)
        htf = {'1m':'1min','5m':'5min','15m':'15min','30m':'30min','1h':'60min','4h':'4hour','1d':'1day'}.get(tf, '15min')
        url = f'https://api.hbdm.com/linear-swap-ex/market/history/kline?contract_code={hsym}&period={htf}&size={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k['id'])*1000, 'o': float(k['open']), 'c': float(k['close'])} for k in reversed(r.get('data', []))]
    elif ex == 'toobit':
        url = f'https://api.toobit.com/quote/v1/klines?symbol={sym}&interval={tf}&limit={limit}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k[0]), 'o': float(k[1]), 'c': float(k[4])} for k in r]
    elif ex == 'lbank':
        lsym = (sym[:-4] + '_usdt' if sym.endswith('USDT') else sym).lower()
        ltf = {'1m':'minute1','5m':'minute5','15m':'minute15','30m':'minute30','1h':'hour1','4h':'hour4','1d':'day1'}.get(tf, 'minute15')
        url = f'https://api.lbank.info/v2/kline.do?symbol={lsym}&size={limit}&type={ltf}&time={int(time.time())}'
        r = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=headers), context=ctx, timeout=6).read())
        return [{'ts': int(k[0])*1000, 'o': float(k[1]), 'c': float(k[4])} for k in r.get('data', [])]

for ex in ['bitunix', 'binance', 'bybit', 'bingx', 'gateio', 'htx', 'toobit', 'lbank']:
    try:
        c = parse_candles(ex, 'BTCUSDT', '15m', 2)
        close_p = c[-1]['c']
        ts = c[-1]['ts']
        print(f'{ex}: OK! latest candle close={close_p} ts={ts}')
    except Exception as e:
        print(f'{ex}: err {e}')
