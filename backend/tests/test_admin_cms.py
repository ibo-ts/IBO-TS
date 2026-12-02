"""Tests for APK-only Admin CMS routes and pre-save conflict guardrails."""
from fastapi.testclient import TestClient

from api.app import app

client = TestClient(app)
APK_HEADERS = {"X-Admin-App-Client": "IBO-TS-ADMIN-APK/1.0"}


def test_web_browser_blocked_from_admin_cms():
    res = client.post(
        "/api/v1/admin-cms/login",
        json={"username": "Ali.khani0916", "password": "Ali0916/"},
    )
    assert res.status_code == 403


def test_apk_login_and_schema_and_guardrails():
    login_res = client.post(
        "/api/v1/admin-cms/login",
        headers=APK_HEADERS,
        json={"username": "Ali.khani0916", "password": "Ali0916/"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    auth_headers = {**APK_HEADERS, "Authorization": f"Bearer {token}"}

    schema_res = client.get("/api/v1/admin-cms/schema", headers=auth_headers)
    assert schema_res.status_code == 200
    data = schema_res.json()
    assert data["admin"]["username"] == "Ali.khani0916"
    assert len(data["sections"]) >= 4

    bad_values = dict(data["values"])
    bad_values["com_default_lang"] = "fa"
    bad_values["scanner_max_leverage"] = 50

    save_res = client.post(
        "/api/v1/admin-cms/validate-and-save",
        headers=auth_headers,
        json={"values": bad_values},
    )
    assert save_res.status_code == 200
    save_data = save_res.json()
    assert save_data["saved"] is False
    assert save_data["status"] == "blocked"
    assert len(save_data["errors"]) >= 2
