"""Tests for the Cloudflare-native transactional email transport.

Everything is local: urllib is mocked, so no network request leaves the
machine. No external email service is contacted.
"""

import io
import json
import urllib.error

from core import cloudflare_email


class _FakeResponse:
    status = 200

    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_disabled_transport_is_never_reported_as_sent(capsys, monkeypatch):
    monkeypatch.setattr(cloudflare_email, "WORKER_URL", "")
    monkeypatch.setattr(cloudflare_email, "API_TOKEN", "")

    assert cloudflare_email.is_configured() is False
    assert cloudflare_email.send_transactional_email("a@b.com", "s", "t", "<b>h</b>") is False
    assert "LOCAL DRAFT / NOT SENT TO EXTERNAL SERVICE" in capsys.readouterr().out


def test_success_payload_and_auth_header(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return _FakeResponse(json.dumps({"success": True}).encode())

    monkeypatch.setattr(cloudflare_email, "WORKER_URL", "https://worker.example/send")
    monkeypatch.setattr(cloudflare_email, "API_TOKEN", "secret-token")
    monkeypatch.setattr(cloudflare_email.urllib.request, "urlopen", fake_urlopen)

    assert cloudflare_email.send_transactional_email(
        "user@example.com", "Subject", "plain", "<p>html</p>"
    ) is True
    assert captured["url"] == "https://worker.example/send"
    assert captured["headers"]["Authorization"] == "Bearer secret-token"
    assert captured["body"]["to"] == "user@example.com"
    assert captured["body"]["html"] == "<p>html</p>"


def test_http_error_returns_false(monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, io.BytesIO(b"{}"))

    monkeypatch.setattr(cloudflare_email, "WORKER_URL", "https://worker.example/send")
    monkeypatch.setattr(cloudflare_email, "API_TOKEN", "secret-token")
    monkeypatch.setattr(cloudflare_email.urllib.request, "urlopen", fake_urlopen)

    assert cloudflare_email.send_transactional_email("user@example.com", "s", "t", "h") is False
