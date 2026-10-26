"""Regression tests for container listen-port resolution (run 40230826807).

The unified container serves nginx on PORT=10000 and the backend on
APP_PORT=3001. Choosing PORT for the backend made both bind the same port,
so the health check failed and every Render deploy stayed on the old release.
"""

from core.config import resolve_listen_port, settings


def test_app_port_wins_over_public_port(monkeypatch):
    monkeypatch.setenv("APP_PORT", "3001")
    monkeypatch.setenv("PORT", "10000")
    assert resolve_listen_port() == 3001


def test_public_port_is_used_when_app_port_missing(monkeypatch):
    monkeypatch.delenv("APP_PORT", raising=False)
    monkeypatch.setenv("PORT", "10000")
    assert resolve_listen_port() == 10000


def test_empty_app_port_falls_back_to_public_port(monkeypatch):
    monkeypatch.setenv("APP_PORT", "")
    monkeypatch.setenv("PORT", "10000")
    assert resolve_listen_port() == 10000


def test_settings_default_when_no_port_is_set(monkeypatch):
    monkeypatch.delenv("APP_PORT", raising=False)
    monkeypatch.delenv("PORT", raising=False)
    assert resolve_listen_port() == settings.APP_PORT
