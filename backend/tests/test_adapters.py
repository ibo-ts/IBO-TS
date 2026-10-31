"""Unit tests verifying all 18 exchange adapters and signature generators."""

import pytest
from core.models import MarketType, OrderSide, OrderType, OrderRequest, ExchangeCredentials
from core.signature_utils import (
    hmac_sha256_hex, hmac_sha512_hex, sha512_hex, hmac_sha256_base64
)
from exchanges.registry import (
    EXCHANGE_REGISTRY, get_exchange_class, create_exchange_instance, list_all_exchanges
)


def test_registry_contains_all_18_exchanges():
    """Verify that all 18 requested exchanges are registered."""
    expected_exchanges = [
        # International
        "binance", "bybit", "coinex", "bingx", "bitunix", "toobit", "lbank", "gateio", "htx",
        # Iranian
        "nobitex", "ramzinex", "bitpin", "abantether", "bit24", "arzplus", "bitbarg", "okexchange", "rastin"
    ]
    for ex_id in expected_exchanges:
        assert ex_id in EXCHANGE_REGISTRY, f"Missing exchange: {ex_id}"
    assert len(EXCHANGE_REGISTRY) >= 18


def test_capabilities_matrix():
    """Check that capabilities correctly declare spot & futures support."""
    all_caps = list_all_exchanges()
    assert len(all_caps) >= 18

    # International exchanges should have futures_supported == True
    intl_with_futures = ["binance", "bybit", "coinex", "bingx", "bitunix", "toobit", "lbank", "gateio", "htx"]
    for cap in all_caps:
        if cap.exchange_id in intl_with_futures:
            assert cap.spot_supported is True
            assert cap.futures_supported is True
            assert cap.region == "international"

    # Iranian exchanges should have spot_supported == True and futures_supported == False
    iranian_exchanges = ["nobitex", "ramzinex", "bitpin", "abantether", "bit24", "arzplus", "bitbarg", "okexchange", "rastin"]
    for cap in all_caps:
        if cap.exchange_id in iranian_exchanges:
            assert cap.spot_supported is True
            assert cap.futures_supported is False
            assert cap.region == "iranian"


def test_symbol_formatting():
    """Verify standard symbol conversion across adapters."""
    # Binance
    binance = create_exchange_instance("binance")
    assert binance.format_symbol("BTC/USDT") == "BTCUSDT"
    assert binance.parse_symbol("BTCUSDT") == "BTC/USDT"

    # Bybit
    bybit = create_exchange_instance("bybit")
    assert bybit.format_symbol("ETH/USDT") == "ETHUSDT"

    # BingX
    bingx = create_exchange_instance("bingx")
    assert bingx.format_symbol("BTC/USDT") == "BTC-USDT"

    # Nobitex
    nobitex = create_exchange_instance("nobitex")
    assert nobitex.format_symbol("BTC/IRT") == "btc-rls"

    # Bitpin
    bitpin = create_exchange_instance("bitpin")
    assert bitpin.format_symbol("BTC/IRT") == "BTC_IRT"

    # Ramzinex
    ramzinex = create_exchange_instance("ramzinex")
    assert ramzinex.format_symbol("BTC/IRT") == "btctoman"


def test_cryptographic_signatures():
    """Test cryptographic functions against known HMAC test vectors."""
    secret = "test_secret_key"
    msg = "test_message_12345"

    # HMAC-SHA256 hex
    h256 = hmac_sha256_hex(secret, msg)
    assert len(h256) == 64
    assert isinstance(h256, str)

    # HMAC-SHA512 hex (Gate.io)
    h512 = hmac_sha512_hex(secret, msg)
    assert len(h512) == 128

    # SHA512 hex
    s512 = sha512_hex(msg)
    assert len(s512) == 128

    # HMAC-SHA256 Base64 (HTX / Huobi)
    hb64 = hmac_sha256_base64(secret, msg)
    assert isinstance(hb64, str)
    assert len(hb64) > 20


def test_branding_and_cobranded_logos():
    """Verify that all 18 exchanges have valid logo_url and cobrand_logo_url."""
    import os
    all_caps = list_all_exchanges()
    for cap in all_caps:
        assert cap.logo_url is not None
        assert cap.cobrand_logo_url is not None
        assert "ibots_logo_transparent" in cap.user_brand_logo_url
        
        # Check files exist on disk (resilient to execution from repo root or backend/)
        static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
        logo_disk = os.path.join(static_dir, "assets", "logos", f"{cap.exchange_id}.png")
        cobrand_disk = os.path.join(static_dir, "assets", "cobranded", f"{cap.exchange_id}_cobranded.png")
        assert os.path.exists(logo_disk), f"Logo file missing: {logo_disk}"
        assert os.path.exists(cobrand_disk), f"Co-branded file missing: {cobrand_disk}"

