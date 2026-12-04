"""F-15: Redis-backed token revocation/epoch HA fallback and observability."""
import os

os.environ.setdefault("AUTH_SECRET_KEY", "ci-test-auth-secret-key")
os.environ.setdefault("VAULT_MASTER_KEY", "ci-test-vault-master-key")

import core.auth_utils as au


class _BoomRedis:
    def get(self, *a, **k): raise RuntimeError("redis down")
    def incr(self, *a, **k): raise RuntimeError("redis down")
    def setex(self, *a, **k): raise RuntimeError("redis down")
    def exists(self, *a, **k): raise RuntimeError("redis down")


def test_token_state_health_shape(monkeypatch):
    monkeypatch.setattr(au, "_REDIS_CLIENT", None)
    monkeypatch.setattr(au, "_REDIS_INIT_ATTEMPTED", True)
    h = au.get_token_state_health()
    assert h["backend"] in ("memory", "redis")
    assert "redis_configured" in h
    assert "fallback_reads" in h and "fallback_writes" in h


def test_revocation_falls_back_when_redis_errors(monkeypatch):
    monkeypatch.setattr(au, "_redis", lambda: _BoomRedis())
    uid = "u_f15"
    tok = au.create_access_token(uid, "u@t.local", role="user")
    assert au.verify_access_token(tok) is not None
    assert au.revoke_access_token(tok) is True
    assert au.is_access_token_revoked(tok) is True
    assert au.verify_access_token(tok) is None

    rt = au.create_refresh_token(uid, "u@t.local", role="user")
    assert au.revoke_refresh_token(rt) is True
    assert au.is_refresh_token_revoked(rt) is True
    assert au.verify_refresh_token(rt) is None

    e1 = au.get_user_token_epoch(uid)
    e2 = au.revoke_user_tokens(uid)
    assert e2 >= e1 + 1
    h = au.get_token_state_health()
    assert h["redis_errors"] >= 1


def test_health_endpoint_reports_token_state():
    from fastapi.testclient import TestClient
    from api.app import app
    c = TestClient(app)
    r = c.get("/api/v1/health")
    assert r.status_code in (200, 503)
    body = r.json()
    assert "token_state" in body
    ts = body["token_state"]
    assert "backend" in ts
    assert "redis_available" in ts
