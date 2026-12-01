# -*- coding: utf-8 -*-
"""Test every store's purchase-intent path on the live backend."""
import os, sys, json, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BACKEND = os.path.join(ROOT, 'backend')
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)
for line in open(os.path.join(BACKEND, '.env'), encoding='utf-8', errors='ignore'):
    if '=' in line and not line.strip().startswith('#'):
        k, v = line.split('=', 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from core.auth_utils import create_access_token
tok = create_access_token('usr_1793998768', 'test@ibo-ts.com', role='user')

stores = ['bazaar', 'myket', 'iranapps', 'charkhoneh', 'uptodown', 'apkpure', 'aptoide', 'huawei', 'samsung', 'xiaomi']
print('=== authenticated /store-purchase-intent ===')
for s in stores:
    body = json.dumps({'plan_code': '1m', 'store': s, 'has_bot_addon': True}).encode()
    req = urllib.request.Request(
        'http://127.0.0.1:3001/api/v1/subscriptions/store-purchase-intent',
        data=body,
        headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'},
        method='POST')
    try:
        r = urllib.request.urlopen(req, timeout=25)
        j = json.loads(r.read().decode('utf-8', 'ignore'))
        print(f'{s:12} {r.status} direct={j.get("is_direct_gateway")} url={str(j.get("intent_url"))[:90]}')
    except Exception as e:
        try:
            msg = json.loads(e.read().decode('utf-8', 'ignore')).get('detail')
        except Exception:
            msg = str(e)[:60]
        print(f'{s:12} ERR={getattr(e,"code","")} {str(msg)[:90]}')

print('=== guest endpoints ===')
for path in ['myket-guest-intent']:
    body = json.dumps({'plan_code': '1m', 'store': 'myket', 'has_bot_addon': True,
                       'sku_id': 'ibo_plan_1m_bot'}).encode()
    req = urllib.request.Request('http://127.0.0.1:3001/api/v1/subscriptions/' + path,
                                 data=body, headers={'Content-Type': 'application/json'}, method='POST')
    try:
        r = urllib.request.urlopen(req, timeout=25)
        print(path, r.status, r.read(200).decode('utf-8', 'ignore')[:160])
    except Exception as e:
        print(path, 'ERR', getattr(e, 'code', ''))
