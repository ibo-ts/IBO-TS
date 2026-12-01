# -*- coding: utf-8 -*-
"""Diagnose the live Myket store-purchase-intent endpoint with a local JWT."""
import os, sys, json, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
BACKEND = os.path.join(ROOT, 'backend')
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)
HFILE = os.path.join(ROOT, 'backend', '.env')
for line in open(HFILE, encoding='utf-8', errors='ignore'):
    if '=' in line and not line.strip().startswith('#'):
        k, v = line.split('=', 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from core.auth_utils import create_access_token

tok = create_access_token('usr_1793998768', 'test@ibo-ts.com', role='user')
body = json.dumps({'plan_code': '1m', 'store': 'myket', 'has_bot_addon': True}).encode()
req = urllib.request.Request(
    'http://127.0.0.1:3001/api/v1/subscriptions/store-purchase-intent',
    data=body,
    headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'},
    method='POST')
try:
    r = urllib.request.urlopen(req, timeout=25)
    print('status', r.status)
    print(r.read(800).decode('utf-8', 'ignore')[:700])
except Exception as e:
    print('ERR', getattr(e, 'code', ''), type(e).__name__)
    try:
        print(e.read(800).decode('utf-8', 'ignore')[:700])
    except Exception:
        pass
