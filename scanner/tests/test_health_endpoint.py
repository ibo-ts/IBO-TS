"""Regression coverage for the unauthenticated scanner health probe."""

from scanner.smart_server import app


def test_health_probe_is_public_and_returns_health_payload():
    client = app.test_client()
    response = client.get("/api/health")
    assert response.status_code in (200, 503)
    payload = response.get_json()
    assert isinstance(payload, dict)
    assert payload.get("status") in {"healthy", "degraded"}
    assert "loops" in payload
