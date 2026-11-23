import asyncio
from fastapi.testclient import TestClient
from api.app import app

client = TestClient(app)

# Test root endpoint with API host header to get JSON
response = client.get('/', headers={'host': 'api.ibo-ts.com'})
print('Root endpoint (API):', response.status_code, response.json())

# Test signals health endpoint
response = client.get('/api/v1/signals/health')
print('Signals health:', response.status_code, response.json())

# Test exchanges health/connectivity
response = client.get('/api/v1/market/connectivity')
print('Market connectivity:', response.status_code, response.json())

# Test exchanges list
response = client.get('/api/v1/exchanges')
print('Exchanges list:', response.status_code, response.json()['success'])