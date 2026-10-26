"""Regression tests for the structured logging middleware."""

import pytest
import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.middleware.logging import LogContext, _safe_query, setup_logging


def _make_app() -> FastAPI:
    app = FastAPI()
    setup_logging(app)

    @app.get("/ok")
    def ok():
        return {"ok": True}

    @app.get("/boom")
    def boom():
        raise RuntimeError("boom")

    return app


def test_correlation_id_is_echoed():
    client = TestClient(_make_app())
    response = client.get("/ok", headers={"X-Correlation-ID": "abc123"})
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "abc123"


def test_correlation_id_is_generated_when_missing():
    client = TestClient(_make_app())
    response = client.get("/ok")
    assert response.status_code == 200
    assert len(response.headers["X-Correlation-ID"]) == 8


def test_middleware_does_not_mask_exceptions():
    client = TestClient(_make_app(), raise_server_exceptions=True)
    with pytest.raises(RuntimeError, match="boom"):
        client.get("/boom")


def test_log_context_unbinds_keys():
    with LogContext(component="test", request_id="r1"):
        context = structlog.contextvars.get_contextvars()
        assert context["component"] == "test"
        assert context["request_id"] == "r1"

    context = structlog.contextvars.get_contextvars()
    assert "component" not in context
    assert "request_id" not in context


def test_safe_query_redacts_secrets():
    result = _safe_query("token=abc&foo=bar&api_key=xyz")
    assert "abc" not in result
    assert "xyz" not in result
    assert "foo=bar" in result
