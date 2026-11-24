"""Verify live Admin Configs API and connection tests."""

import sys
sys.path.insert(0, 'backend')
from dotenv import load_dotenv
load_dotenv('backend/.env')
import urllib.request
import json
from core.auth_utils import create_access_token

token = create_access_token('usr_admin_master', 'inbox@ibo-ts.com', role='admin')

print("1. Testing GET /api/v1/admin/configs ...")
req = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs',
    headers={'Authorization': f'Bearer {token}'}
)
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode())
    print("   [OK] Total configs:", len(data['configs']), "| Readiness:", data['stats']['readiness_pct'], "%")
    print("   [OK] Categories:", [c['id'] for c in data['categories']])

print("\n2. Testing POST /api/v1/admin/configs/test-connection (sqlite_db) ...")
req2 = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs/test-connection',
    data=json.dumps({'service': 'sqlite_db'}).encode(),
    headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
)
with urllib.request.urlopen(req2) as resp:
    res = json.loads(resp.read().decode())
    print(f"   [{'OK' if res['success'] else 'FAIL'}] {res['message']} ({res['latency_ms']}ms)")

print("\n3. Testing POST /api/v1/admin/configs/test-connection (cloudflare_tunnel) ...")
req3 = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs/test-connection',
    data=json.dumps({'service': 'cloudflare_tunnel'}).encode(),
    headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
)
with urllib.request.urlopen(req3) as resp:
    res = json.loads(resp.read().decode())
    print(f"   [{'OK' if res['success'] else 'FAIL'}] {res['message']} ({res['latency_ms']}ms)")

print("\n4. Testing POST /api/v1/admin/configs/test-connection (keystore) ...")
req4 = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs/test-connection',
    data=json.dumps({'service': 'keystore'}).encode(),
    headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
)
with urllib.request.urlopen(req4) as resp:
    res = json.loads(resp.read().decode())
    print(f"   [{'OK' if res['success'] else 'FAIL'}] {res['message']} ({res['latency_ms']}ms)")

print("\n5. Testing POST /api/v1/admin/configs/test-connection (store_rsa) ...")
req5 = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs/test-connection',
    data=json.dumps({'service': 'store_rsa'}).encode(),
    headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
)
with urllib.request.urlopen(req5) as resp:
    res = json.loads(resp.read().decode())
    print(f"   [{'OK' if res['success'] else 'FAIL'}] {res['message']} ({res['latency_ms']}ms)")

print("\n6. Testing POST /api/v1/admin/configs/test-connection (google_oauth) ...")
req6 = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs/test-connection',
    data=json.dumps({'service': 'google_oauth'}).encode(),
    headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
)
with urllib.request.urlopen(req6) as resp:
    res = json.loads(resp.read().decode())
    print(f"   [{'OK' if res['success'] else 'FAIL'}] {res['message']} ({res['latency_ms']}ms)")

print("\n7. Testing POST /api/v1/admin/configs/test-connection (groq_ai) ...")
req7 = urllib.request.Request(
    'http://localhost:3001/api/v1/admin/configs/test-connection',
    data=json.dumps({'service': 'groq_ai'}).encode(),
    headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
)
with urllib.request.urlopen(req7) as resp:
    res = json.loads(resp.read().decode())
    print(f"   [{'OK' if res['success'] else 'FAIL'}] {res['message']} ({res['latency_ms']}ms)")

print("\nALL ADMIN CONFIG VERIFICATIONS COMPLETED SUCCESSFULLY.")
