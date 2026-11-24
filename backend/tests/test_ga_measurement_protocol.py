# -*- coding: utf-8 -*-
"""Unit and Live Integration Tests for GA4 Measurement Protocol Service."""

import pytest
import os
from backend.core.ga_measurement_protocol import (
    GAMeasurementProtocolService,
    resolve_domain_key,
    hash_user_id,
    ga_service,
)


def test_resolve_domain_key():
    """Verify domain key resolution logic."""
    assert resolve_domain_key("ibo-ts.ir") == "ir"
    assert resolve_domain_key("landing.ibo-ts.ir") == "ir"
    assert resolve_domain_key("https://ibo-ts.ir/signals") == "ir"
    assert resolve_domain_key("ir") == "ir"

    assert resolve_domain_key("ibo-ts.com") == "com"
    assert resolve_domain_key("landing.ibo-ts.com") == "com"
    assert resolve_domain_key("com") == "com"
    assert resolve_domain_key(None) == "com"


def test_credentials_retrieval():
    """Verify that both .ir and .com resolve to expected Measurement IDs and secrets."""
    svc = GAMeasurementProtocolService()

    m_id_ir, secret_ir = svc.get_credentials("ir")
    assert m_id_ir == "G-VSQ9QVPZ1B"
    assert secret_ir == "AIF6K1ziRZyQLbwwAfjIMw"

    m_id_com, secret_com = svc.get_credentials("com")
    assert m_id_com == "G-XE3NG3M502"
    assert secret_com == "nlzznjpMQ-SNUrbHCsVFZg"


def test_payload_builder():
    """Verify GA4 payload structure and pseudonymized user ID."""
    svc = GAMeasurementProtocolService()
    events = [{"name": "test_event", "params": {"key": "val"}}]
    payload = svc.build_payload(events, client_id="test-cid-123", user_id="user@example.com")

    assert payload["client_id"] == "test-cid-123"
    assert "user_id" in payload
    assert payload["user_id"] != "user@example.com"  # Hashed
    assert len(payload["events"]) == 1
    assert payload["consent"]["ad_user_data"] == "DENIED"


@pytest.mark.asyncio
async def test_live_ga4_debug_validation_ir():
    """Live validation of .ir Measurement ID and API Secret against Google GA4 Debug endpoint."""
    svc = GAMeasurementProtocolService()
    result = await svc.send_event_async(
        event_name="test_live_ping_ir",
        params={"test_run": "hermes_squad_validation", "domain": "ibo-ts.ir"},
        domain="ir",
        client_id="test-client-ir-99",
        debug=True,
    )

    assert result["status_code"] == 200
    assert result["success"] is True
    assert result["measurement_id"] == "G-VSQ9QVPZ1B"
    # Google GA4 Debug API returns validationMessages array which must be empty for valid events
    val_msgs = result.get("response", {}).get("validationMessages", [])
    assert len(val_msgs) == 0, f"GA4 Debug validation failed for .ir: {val_msgs}"


@pytest.mark.asyncio
async def test_live_ga4_debug_validation_com():
    """Live validation of .com Measurement ID and API Secret against Google GA4 Debug endpoint."""
    svc = GAMeasurementProtocolService()
    result = await svc.send_event_async(
        event_name="test_live_ping_com",
        params={"test_run": "hermes_squad_validation", "domain": "ibo-ts.com"},
        domain="com",
        client_id="test-client-com-99",
        debug=True,
    )

    assert result["status_code"] == 200
    assert result["success"] is True
    assert result["measurement_id"] == "G-XE3NG3M502"
    val_msgs = result.get("response", {}).get("validationMessages", [])
    assert len(val_msgs) == 0, f"GA4 Debug validation failed for .com: {val_msgs}"
